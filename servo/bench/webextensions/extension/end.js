document.documentElement.dataset.end = document.readyState;
document.documentElement.dataset.bodyAtEnd = String(!!document.body);
document.documentElement.dataset.pageGlobal = typeof globalThis.fixturePage;
document.documentElement.dataset.events += "E";
