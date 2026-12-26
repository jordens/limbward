/* global fetchWithProgress */
// A station edit can need an observer-supplied height before it can be calculated.
export async function postPlan(query, plan, supplyHeight) {
  // The deferred map has its own status beside the figure.
  const request = query === "?terrain-map" ? fetch : fetchWithProgress;
  const send = () =>
    request(location.pathname + query, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(plan),
    });
  let response = await send();
  if (response.status === 422 && supplyHeight) {
    const site = plan.stations.find(
      (site) => site.name === plan.active_station && site.height == null,
    );
    if (site && supplyHeight(site)) response = await send();
  }
  if (!response.ok) throw new Error(await response.text());
  return response;
}
