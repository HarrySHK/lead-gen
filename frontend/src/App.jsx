import { useCallback, useEffect, useRef, useState } from "react";
import {
  downloadLeadsExport,
  fetchActiveRun,
  fetchHealth,
  fetchLeads,
  fetchMeta,
  fetchRun,
  fetchSalesNavImport,
  subscribeRunEvents,
} from "./api/client.js";
import Header from "./components/Header.jsx";
import LeadFiltersBar from "./components/LeadFiltersBar.jsx";
import RunStatusPanel from "./components/RunStatusPanel.jsx";
import SavedProfilesPanel from "./components/SavedProfilesPanel.jsx";
import SalesNavImportPanel from "./components/SalesNavImportPanel.jsx";
import SearchPanel from "./components/SearchPanel.jsx";
import VirtualLeadsTable from "./components/VirtualLeadsTable.jsx";
import useDebouncedValue from "./hooks/useDebouncedValue.js";
import { EMPTY_UI_FILTERS, uiFiltersToApi } from "./utils/leadFilters.js";

const TERMINAL_RUN_STATUSES = new Set(["completed", "failed", "cancelled"]);
const ACTIVE_RUN_STORAGE_KEY = "lg_active_run_id";
const PAGE_SIZE = 50;

function persistActiveRunId(runId) {
  if (runId) {
    sessionStorage.setItem(ACTIVE_RUN_STORAGE_KEY, runId);
  }
}

function clearPersistedActiveRunId() {
  sessionStorage.removeItem(ACTIVE_RUN_STORAGE_KEY);
}

export default function App() {
  const [meta, setMeta] = useState(null);
  const [bootError, setBootError] = useState("");
  const [bootLoading, setBootLoading] = useState(true);

  const [activeRun, setActiveRun] = useState(null);
  const [activeImportBatch, setActiveImportBatch] = useState(null);
  const [scopeRunOnly, setScopeRunOnly] = useState(false);
  const [scopeImportOnly, setScopeImportOnly] = useState(false);
  const [uiFilters, setUiFilters] = useState(EMPTY_UI_FILTERS);
  const debouncedSearch = useDebouncedValue(uiFilters.search);

  const [leads, setLeads] = useState([]);
  const [leadsTotal, setLeadsTotal] = useState(0);
  const [leadsPage, setLeadsPage] = useState(1);
  const [leadsLoading, setLeadsLoading] = useState(false);
  const [exporting, setExporting] = useState(false);

  const leadsRefreshRef = useRef({
    leadsPage,
    uiFilters,
    debouncedSearch,
    scopeRunOnly,
    scopeImportOnly,
    activeImportBatch,
  });
  leadsRefreshRef.current = {
    leadsPage,
    uiFilters,
    debouncedSearch,
    scopeRunOnly,
    scopeImportOnly,
    activeImportBatch,
  };

  const loadLeads = useCallback(
    async (page, filterState, run, forceRunScope = false) => {
      setLeadsLoading(true);
      try {
        const apiFilters = uiFiltersToApi(
          { ...filterState, search: debouncedSearch, page, pageSize: PAGE_SIZE },
          {
            runId: run?.id,
            scopeRunOnly: forceRunScope || scopeRunOnly,
            importBatchId: activeImportBatch?.id,
            scopeImportOnly,
          },
        );
        const data = await fetchLeads(apiFilters);
        setLeads(data.items);
        setLeadsTotal(data.total);
      } catch (err) {
        setBootError(err instanceof Error ? err.message : "Failed to load leads");
      } finally {
        setLeadsLoading(false);
      }
    },
    [debouncedSearch, scopeRunOnly, scopeImportOnly, activeImportBatch?.id],
  );

  useEffect(() => {
    let cancelled = false;

    async function boot() {
      setBootLoading(true);
      setBootError("");
      try {
        const [healthData, metaData] = await Promise.all([fetchHealth(), fetchMeta()]);
        if (healthData?.status !== "ok") {
          throw new Error("Service is temporarily unavailable");
        }
        if (!cancelled) {
          setMeta(metaData);
        }
      } catch (err) {
        if (!cancelled) {
          setBootError(err instanceof Error ? err.message : "Unable to reach the server");
        }
      } finally {
        if (!cancelled) {
          setBootLoading(false);
        }
      }
    }

    boot();

    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (bootLoading || bootError) {
      return undefined;
    }

    let cancelled = false;

    async function restoreActiveRun() {
      const storedId = sessionStorage.getItem(ACTIVE_RUN_STORAGE_KEY);
      if (storedId) {
        try {
          const run = await fetchRun(storedId);
          if (cancelled) {
            return;
          }
          setActiveRun(run);
          if (!TERMINAL_RUN_STATUSES.has(run.status)) {
            setScopeRunOnly(true);
            setScopeImportOnly(false);
          }
          return;
        } catch {
          clearPersistedActiveRunId();
        }
      }

      try {
        const run = await fetchActiveRun();
        if (cancelled) {
          return;
        }
        setActiveRun(run);
        setScopeRunOnly(true);
        setScopeImportOnly(false);
        persistActiveRunId(run.id);
      } catch {
        // no scrape in progress
      }
    }

    void restoreActiveRun();

    return () => {
      cancelled = true;
    };
  }, [bootLoading, bootError]);

  useEffect(() => {
    if (!bootLoading && !bootError) {
      loadLeads(leadsPage, uiFilters, activeRun);
    }
  }, [
    leadsPage,
    uiFilters,
    debouncedSearch,
    activeRun,
    scopeRunOnly,
    scopeImportOnly,
    activeImportBatch?.id,
    loadLeads,
    bootLoading,
    bootError,
  ]);

  useEffect(() => {
    const terminalImport = new Set(["completed", "failed"]);
    if (!activeImportBatch?.id || terminalImport.has(activeImportBatch.status)) {
      return undefined;
    }
    const timer = setInterval(async () => {
      try {
        const fresh = await fetchSalesNavImport(activeImportBatch.id);
        setActiveImportBatch(fresh);
        void loadLeads(leadsPage, uiFilters, activeRun);
        if (terminalImport.has(fresh.status)) {
          setScopeImportOnly(true);
        }
      } catch {
        // ignore transient poll errors
      }
    }, 4000);
    return () => clearInterval(timer);
  }, [activeImportBatch?.id, activeImportBatch?.status, leadsPage, uiFilters, activeRun, loadLeads]);

  useEffect(() => {
    if (!activeRun?.id || TERMINAL_RUN_STATUSES.has(activeRun.status)) {
      return undefined;
    }

    const unsubscribe = subscribeRunEvents(
      activeRun.id,
      (run) => {
        setActiveRun(run);
        const snap = leadsRefreshRef.current;
        const page = TERMINAL_RUN_STATUSES.has(run.status) ? 1 : snap.leadsPage;
        void loadLeads(
          page,
          { ...snap.uiFilters, search: snap.debouncedSearch },
          run,
          !TERMINAL_RUN_STATUSES.has(run.status),
        );
        persistActiveRunId(run.id);
        if (TERMINAL_RUN_STATUSES.has(run.status)) {
          setScopeRunOnly(true);
          setLeadsPage(1);
        }
      },
      () => {},
    );

    return unsubscribe;
  }, [activeRun?.id, activeRun?.status, loadLeads]);

  useEffect(() => {
    if (!activeRun?.id || TERMINAL_RUN_STATUSES.has(activeRun.status)) {
      return undefined;
    }

    async function refreshRunFromServer() {
      try {
        const fresh = await fetchRun(activeRun.id);
        setActiveRun(fresh);
        const snap = leadsRefreshRef.current;
        void loadLeads(
          snap.leadsPage,
          { ...snap.uiFilters, search: snap.debouncedSearch },
          fresh,
          true,
        );
        persistActiveRunId(fresh.id);
        if (TERMINAL_RUN_STATUSES.has(fresh.status)) {
          setScopeRunOnly(true);
          setLeadsPage(1);
        }
      } catch {
        // ignore transient poll errors
      }
    }

    const timer = setInterval(() => {
      void refreshRunFromServer();
    }, 4000);

    function onVisibilityChange() {
      if (document.visibilityState === "visible") {
        void refreshRunFromServer();
      }
    }
    document.addEventListener("visibilitychange", onVisibilityChange);

    return () => {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", onVisibilityChange);
    };
  }, [activeRun?.id, activeRun?.status, loadLeads]);

  function handleImportActive(batch) {
    setActiveImportBatch(batch);
    setScopeImportOnly(true);
    setScopeRunOnly(false);
    setLeadsPage(1);
    setUiFilters(EMPTY_UI_FILTERS);
    void loadLeads(1, EMPTY_UI_FILTERS, null);
  }

  function handleRunStarted(run) {
    setActiveRun(run);
    persistActiveRunId(run.id);
    setScopeRunOnly(true);
    setScopeImportOnly(false);
    setLeadsPage(1);
    setUiFilters(EMPTY_UI_FILTERS);
    setLeads([]);
    setLeadsTotal(0);
  }

  function handleFiltersChange(next) {
    setUiFilters(next);
    setLeadsPage(1);
  }

  function handlePageChange(page) {
    setLeadsPage(page);
  }

  async function handleExport() {
    setExporting(true);
    setBootError("");
    try {
      const apiFilters = uiFiltersToApi(
        { ...uiFilters, search: debouncedSearch },
        {
          runId: activeRun?.id,
          scopeRunOnly,
          importBatchId: activeImportBatch?.id,
          scopeImportOnly,
        },
      );
      await downloadLeadsExport(apiFilters);
    } catch (err) {
      setBootError(err instanceof Error ? err.message : "Export failed");
    } finally {
      setExporting(false);
    }
  }

  return (
    <div className="app-shell">
      <Header appName={meta?.app_name || "Lead Generation Tool"} />
      <main className="app-main">
        <section className="hero">
          <h1>Find and enrich local business leads</h1>
          <p className="hero-copy">
            Search by category and location, review owner contact data, filter your results, and
            export to Excel. Save profiles to rerun searches manually or on a schedule.
          </p>
        </section>

        {bootError ? (
          <div className="banner banner-error" role="alert">
            {bootError}
          </div>
        ) : null}

        {bootLoading ? <p className="muted boot-loading">Loading workspace…</p> : null}

        <div className="workspace-grid">
          <SearchPanel onRunStarted={handleRunStarted} disabled={bootLoading || Boolean(bootError)} />
          <RunStatusPanel run={activeRun} />
        </div>

        <SavedProfilesPanel onRunStarted={handleRunStarted} />

        <SalesNavImportPanel onImportActive={handleImportActive} />

        <LeadFiltersBar
          filters={uiFilters}
          onChange={handleFiltersChange}
          onExport={handleExport}
          exporting={exporting}
          scopeRunOnly={scopeRunOnly}
          onScopeRunOnlyChange={setScopeRunOnly}
          scopeImportOnly={scopeImportOnly}
          onScopeImportOnlyChange={setScopeImportOnly}
          importBatchActive={Boolean(activeImportBatch?.id)}
        />

        <VirtualLeadsTable
          leads={leads}
          total={leadsTotal}
          page={leadsPage}
          pageSize={PAGE_SIZE}
          loading={leadsLoading}
          onPageChange={handlePageChange}
          onLeadDeleted={() => loadLeads(leadsPage, uiFilters, activeRun)}
        />
      </main>
    </div>
  );
}
