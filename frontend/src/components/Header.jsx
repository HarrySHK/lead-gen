export default function Header({ appName }) {
  return (
    <header className="site-header">
      <div className="brand">
        <span className="brand-mark" aria-hidden="true">
          LG
        </span>
        <div>
          <p className="brand-title">{appName}</p>
          <p className="brand-subtitle">Local business lead workspace</p>
        </div>
      </div>
    </header>
  );
}
