// Only an issued project carries predictions. Edits preserve the input station
// order, which can differ from the displayed order by distance to the limb.
export function editablePlan({ prediction, ...inputs }) {
  return inputs;
}

export function projectState(event) {
  const {
    stations,
    array_reference,
    terrain,
    timeline_epoch,
    elevation_sources,
  } = event;
  return [
    array_reference?.latitude,
    array_reference?.longitude,
    array_reference?.height,
    terrain,
    timeline_epoch,
    stations.map((site) => [
      site.name,
      site.latitude,
      site.longitude,
      site.height,
      elevation_sources?.[site.height_source] ?? site.height_source,
    ]),
  ];
}

export function editedAperture(site, latitude, longitude, height) {
  const moved = latitude !== site.latitude || longitude !== site.longitude;
  if (!moved && height === site.height) return null;
  const draft = { ...site, latitude, longitude, height };
  if (moved) delete draft.mapped_surface;
  if (height !== site.height) draft.height_source = "manual";
  else if (moved && site.height_source !== "manual") {
    // Let the planner resolve a new surface at the proposed coordinates.
    delete draft.height;
    delete draft.height_source;
  }
  return draft;
}

export function withStation(event, station) {
  const index = event.stations.findIndex((site) => site.name === station.name);
  const stations =
    index < 0
      ? [...event.stations, station]
      : event.stations.with(index, station);
  return {
    ...editablePlan(event),
    stations,
    active_station: station.name,
    station_count: stations.length,
  };
}

export function placeStation(event, { lat, lng }) {
  const names = new Set(event.stations.map((site) => site.name));
  for (let i = 0; i < 64; i++) {
    const prefix = Math.floor(i / 26);
    const name =
      (prefix ? String.fromCharCode(64 + prefix) : "") +
      String.fromCharCode(65 + (i % 26));
    if (!names.has(name))
      return withStation(event, { name, latitude: lat, longitude: lng });
  }
}

export function withoutStation(event, name) {
  const index = event.stations.findIndex((site) => site.name === name);
  const stations = event.stations.toSpliced(index, 1);
  return {
    ...editablePlan(event),
    stations,
    station_count: stations.length,
    active_station: (stations[index] ?? stations.at(-1)).name,
  };
}
