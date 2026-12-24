export function resolveCountryName(countries, code) {
  const match = countries.find((item) => item.code === code);
  return match ? match.name : "";
}

export function resolveStateName(states, code) {
  const match = states.find((item) => item.code === code);
  return match ? match.name : "";
}
