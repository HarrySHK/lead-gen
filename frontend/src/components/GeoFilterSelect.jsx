import { useEffect, useState } from "react";
import GeoSelect from "./GeoSelect.jsx";

const emptyGeo = {
  countryCode: "",
  countryName: "",
  stateCode: "",
  stateName: "",
  city: "",
};

export default function GeoFilterSelect({ country, state, city, onChange, disabled = false }) {
  const [geo, setGeo] = useState(emptyGeo);

  useEffect(() => {
    if (!country && !state && !city) {
      setGeo(emptyGeo);
    }
  }, [country, state, city]);

  function handleGeoChange(next) {
    setGeo(next);
    onChange({
      country: next.countryName || "",
      state: next.stateName || "",
      city: next.city || "",
    });
  }

  return (
    <GeoSelect
      countryCode={geo.countryCode}
      stateCode={geo.stateCode}
      city={geo.city}
      onChange={handleGeoChange}
      disabled={disabled}
      required={false}
    />
  );
}
