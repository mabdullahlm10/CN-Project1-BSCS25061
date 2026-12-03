// All requests use relative URLs (/api/v1/...), so they go to the same
// server that served the page (Nginx on VM1), which proxies them to VM2.
// The browser sends the HttpOnly JWT cookie automatically; this code
// never sees or stores the token.

export async function api(method, path, body) {
  const options = { method, headers: {}, credentials: "same-origin" };
  if (body) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }

  const res = await fetch("/api/v1" + path, options);

  let json = {};
  try {
    json = await res.json();
  } catch {
    // e.g. Nginx 429 page is not JSON
  }

  if (!res.ok) {
    const message =
      json.error || (res.status === 429 ? "Too many attempts, wait a minute" : "Request failed");
    throw new Error(`${res.status}: ${message}`);
  }
  return json.data;
}
