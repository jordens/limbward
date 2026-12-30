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

// A manual aperture height follows the instrument. A surface estimate belongs
// to one position, so omit it on a move to request a fresh estimate.
export function editedAperture(site, latitude, longitude, height) {
  const moved = latitude !== site.latitude || longitude !== site.longitude;
  if (site.latitude != null && !moved && height === site.height) return null;
  const draft = { ...site, latitude, longitude, height };
  if (moved) delete draft.mapped_surface;
  if (height !== site.height) draft.height_source = "manual";
  else if (moved && site.height_source !== "manual") {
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
  };
}

export function withoutStation(event, name) {
  const index = event.stations.findIndex((site) => site.name === name);
  const stations = event.stations.toSpliced(index, 1);
  return {
    ...editablePlan(event),
    stations,
    active_station: (stations[index] ?? stations.at(-1)).name,
  };
}
