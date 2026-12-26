/* global L, grazeBand */
/* exported stationKml */

function stationKml({ event, stations, guide, corridor }) {
  const ns = "http://www.opengis.net/kml/2.2";
  const xml = document.implementation.createDocument(ns, "kml", null);
  function element(parent, tag, text) {
    const child = xml.createElementNS(ns, tag);
    if (text !== undefined) child.textContent = text;
    parent.appendChild(child);
    return child;
  }
  function feature(parent, tag, name, description) {
    const item = element(parent, tag);
    element(item, "name", name);
    if (description) element(item, "description", description);
    return item;
  }
  const issue = event.prediction?.provenance;
  const doc = feature(
    xml.documentElement,
    "Document",
    event.epoch.slice(0, 10) + " · " + event.title,
    [
      document.querySelector('meta[name="generator"]').content,
      issue?.computed_utc && "Calculated " + issue.computed_utc,
      issue?.replay_sha256 && "Prediction inputs " + issue.replay_sha256,
      document.querySelector("#elevation-data")?.textContent.trim(),
    ]
      .filter(Boolean)
      .join("\n"),
  );
  // A scan vertex carries time in its third field. Only station pins have altitude.
  function coordinate([lat, lon]) {
    return L.Util.wrapNum(lon, [-180, 180], true) + "," + lat;
  }
  function point(parent, name, position, description, height) {
    const pin = element(
      feature(parent, "Placemark", name, description),
      "Point",
    );
    let value = coordinate(position);
    if (Number.isFinite(height)) {
      element(pin, "altitudeMode", "relativeToGround");
      value += "," + height;
    }
    element(pin, "coordinates", value);
  }
  function line(parent, name, points, color, description) {
    const mark = feature(parent, "Placemark", name, description);
    const style = element(element(mark, "Style"), "LineStyle");
    element(style, "color", color); // KML uses alpha, blue, green, red.
    element(style, "width", "2");
    const geometry = element(mark, "LineString");
    element(geometry, "tessellate", "1");
    element(geometry, "coordinates", points.map(coordinate).join(" "));
    return mark;
  }
  const pins = feature(doc, "Folder", "Stations");
  const bearings = feature(
    doc,
    "Folder",
    "Stellar bearings · 200 m on the ground",
  );
  const guides = feature(doc, "Folder", "Placement guides");
  for (const site of stations) {
    const position = [site.latitude, site.longitude];
    const source =
      site.height_source === "reference"
        ? "Event reference height"
        : site.height_source;
    point(
      pins,
      site.name,
      position,
      [
        `Aperture height above ellipsoid: ${site.height.toFixed(2)} m${source ? " (" + source + ")" : ""}`,
        site.window_label && "Prediction window " + site.window_label,
        site.sightline &&
          `Star at closest approach · azimuth ${site.sightline.azimuth[1].toFixed(2)}°, altitude ${site.sightline.altitude[1].toFixed(2)}°`,
      ]
        .filter(Boolean)
        .join("\n"),
      site.height_above_ground_m,
    );
    if (site.sightline) {
      const { end, surface } = site.sightline;
      line(bearings, site.name, [position, end], "ff70603d");
      if (surface?.point && surface.margin < 0)
        point(bearings, site.name + " · mapped obstruction", surface.point);
    }
  }
  if (guide) {
    for (const [i, parallel] of guide.station_parallels.entries())
      line(guides, stations[i].name + " · along track", parallel, "ff756647");
    line(
      guides,
      "Cross-track transect",
      guide.points,
      "ff756647",
      "Vertices follow increasing cross-track offset.",
    );
    const zero = guide.offsets.indexOf(0);
    if (zero >= 0) point(guides, "Cross-track zero", guide.points[zero]);
    if (guide.offsets.at(-1) > 0)
      point(
        guides,
        "+" + Math.round(guide.offsets.at(-1)) + " m cross-track",
        guide.points.at(-1),
      );
  }
  function sampleIndices(points) {
    return new Set([0, Math.floor(points.length / 2), points.length - 1]);
  }
  if (guide?.scan) {
    const scan = guide.scan;
    const group = feature(doc, "Folder", "Lunar limb scan");
    const utc = scan.points.map(([, , seconds]) =>
      new Date(
        Date.parse(scan.epoch) + Math.round(seconds * 1000),
      ).toISOString(),
    );
    const mark = line(
      group,
      "Lunar limb scan",
      scan.points,
      "ff682580",
      `Reception time at each vertex at ${scan.height_m.toFixed(2)} m ellipsoidal height. Occulted toward ${scan.dark_bearing.toFixed(1)}° true.`,
    );
    const extra = xml.createElementNS(ns, "ExtendedData");
    mark.insertBefore(extra, mark.lastElementChild);
    const data = element(extra, "Data");
    data.setAttribute("name", "vertexUtc");
    element(data, "value", utc.join(" "));
    for (const i of sampleIndices(utc)) {
      point(group, utc[i].slice(11, -1) + " UTC", scan.points[i], utc[i]);
    }
  }
  if (corridor?.nodes.length >= 2) {
    const regional = feature(doc, "Folder", "Regional scouting");
    const nodes = corridor.nodes;
    line(
      regional,
      "Mean-limb graze limit",
      nodes.map((n) => n.centre),
      "ff785f30",
      `Sites where the star just grazes the smooth reference Moon. Times of closest approach run from ${nodes[0].epoch} to ${nodes.at(-1).epoch} along the line.`,
    );
    line(
      regional,
      "Estimated multi-contact band",
      grazeBand(nodes),
      "ff6b5624",
      `Interpolated between regional transects. Minimum selected crossing count: ${corridor.minimum_crossings}.`,
    );
    const ticks = feature(regional, "Folder", "Central graze · UTC");
    element(ticks, "visibility", "0");
    for (const i of sampleIndices(nodes)) {
      const node = nodes[i];
      point(ticks, node.epoch.slice(11, 19) + " UTC", node.centre, node.epoch);
    }
  }
  return new Blob([new XMLSerializer().serializeToString(xml)], {
    type: "application/vnd.google-earth.kml+xml",
  });
}
