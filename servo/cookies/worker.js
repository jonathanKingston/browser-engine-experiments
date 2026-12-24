// A dedicated, shared or service worker that fetches a URL with credentials and reports the reply.
const report = async (port, url) => {
  const response = await fetch(url, {credentials: "include"});
  port.postMessage(await response.json());
};
if (self.ServiceWorkerGlobalScope) {
  onmessage = event => event.waitUntil(report(event.source, event.data));
} else if (self.SharedWorkerGlobalScope) {
  onconnect = ({ports: [port]}) => port.onmessage = event => report(port, event.data);
} else {
  onmessage = event => report(self, event.data);
}
