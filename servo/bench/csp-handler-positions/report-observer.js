// Keep this fixture separate from probe.js so its paired measurements stay fixed.
(() => {
  "use strict";
  const mode = new URLSearchParams(location.search).get("mode");
  const result = {mode, cases: [], reports: [], events: [], done: false};
  window.observerPositionResults = result;
  const caseName = sample => /^\/\*case:([a-z-]+)\*\//.exec(sample || "")?.[1] || null;
  document.addEventListener("securitypolicyviolation", event => {
    result.events.push({case: caseName(event.sample), sourceFile: event.sourceFile,
      lineNumber: event.lineNumber, columnNumber: event.columnNumber,
      disposition: event.disposition, effectiveDirective: event.effectiveDirective,
      blockedURI: event.blockedURI, sample: event.sample,
      target: event.target.id || event.target.nodeName});
  });
  let observer;
  let observerError;
  try {
    observer = new ReportingObserver(reports => {
      for (const report of reports) {
        result.reports.push({case: caseName(report.body.sample), type: report.type,
          url: report.url, body: JSON.parse(JSON.stringify(report.body))});
      }
    }, {types: ["csp-violation"]});
    observer.observe();
  } catch (error) {
    observerError = String(error);
  }
  const eventsFor = name => result.events.filter(event => event.case === name);
  const reportsFor = name => result.reports.filter(report => report.case === name);
  const turn = () => new Promise(resolve => setTimeout(resolve, 80));
  const equal = (name, actual, expected) => ({name, actual, expected,
    pass: JSON.stringify(actual) === JSON.stringify(expected)});
  const columnCheck = (name, actual, expected) => ({name, actual, expected,
    pass: Array.isArray(expected) ? expected.includes(actual) : actual === expected});
  const executions = element => +(element.dataset.executions || 0);

  async function checkCase(name, element, position) {
    for (let i = 0; i < 25 && (!eventsFor(name).length || !reportsFor(name).length); i++) {
      await turn();
    }
    const checks = [equal("DOM events before first click", eventsFor(name).length, 1),
      equal("observer reports before first click", reportsFor(name).length, 1)];
    element.click();
    element.click();
    await turn();
    const events = eventsFor(name);
    const reports = reportsFor(name);
    checks.push(equal("DOM events after two clicks", events.length, 1));
    checks.push(equal("observer reports after two clicks", reports.length, 1));
    checks.push(equal("executions after two clicks", executions(element), mode === "report-only" ? 2 : 0));
    const disposition = mode === "report-only" ? "report" : "enforce";
    for (const [index, report] of reports.entries()) {
      const body = report.body;
      const sourceFile = position.sourceFile === null ? null : new URL(position.sourceFile, location.href).href;
      checks.push(equal(`report ${index} sourceFile`, body.sourceFile, sourceFile));
      checks.push(equal(`report ${index} lineNumber`, body.lineNumber, position.lineNumber));
      checks.push(columnCheck(`report ${index} columnNumber`, body.columnNumber, position.columns));
      checks.push(equal(`report ${index} disposition`, body.disposition, disposition));
      checks.push(equal(`report ${index} directive`, body.effectiveDirective, "script-src-attr"));
      checks.push(equal(`report ${index} blockedURL`, body.blockedURL, "inline"));
      checks.push(equal(`report ${index} type`, report.type, "csp-violation"));
      checks.push(equal(`report ${index} URL`, report.url, location.href));
      checks.push(equal(`report ${index} documentURL`, body.documentURL, location.href));
    }
    for (const [index, event] of events.entries()) {
      const sourceFile = position.sourceFile === null ? location.href : new URL(position.sourceFile, location.href).href;
      checks.push(equal(`event ${index} sourceFile`, event.sourceFile, sourceFile));
      checks.push(equal(`event ${index} lineNumber`, event.lineNumber, position.lineNumber ?? 0));
      checks.push(columnCheck(`event ${index} columnNumber`, event.columnNumber, position.columns ?? 0));
      checks.push(equal(`event ${index} disposition`, event.disposition, disposition));
      checks.push(equal(`event ${index} directive`, event.effectiveDirective, "script-src-attr"));
      checks.push(equal(`event ${index} blockedURI`, event.blockedURI, "inline"));
    }
    const afterClicks = executions(element);
    element.removeAttribute("onclick");
    element.click();
    await turn();
    checks.push(equal("execution unchanged after removal", executions(element), afterClicks));
    checks.push(equal("DOM events unchanged after removal", eventsFor(name).length, 1));
    checks.push(equal("observer reports unchanged after removal", reportsFor(name).length, 1));
    result.cases.push({name, expected: position, reports, events, checks,
      pass: checks.every(check => check.pass)});
    element.remove();
  }

  async function run() {
    if (observerError) throw new Error(observerError);
    const expected = await (await fetch("/observer-expected.json")).json();
    await checkCase("parser-observer", document.getElementById("parser-observer"), expected.parser);
    const element = document.createElement("button");
    element.id = "dynamic-observer";
    document.body.append(element);
    element.setAttribute("onclick", "/*case:dynamic-observer*/this.dataset.executions=String(+(this.dataset.executions||0)+1)"); // @position dynamic-observer
    await checkCase("dynamic-observer", element, expected.dynamic);
    await turn();
    result.checks = [equal("total DOM event count", result.events.length, 2),
      equal("total observer report count", result.reports.length, 2)];
    observer.disconnect();
    result.done = true;
    result.pass = result.cases.every(row => row.pass) && result.checks.every(check => check.pass);
    await fetch(`/done?mode=${mode}`, {method: "POST", body: JSON.stringify(result)});
  }
  document.addEventListener("DOMContentLoaded", () => run().catch(async error => {
    result.done = true;
    result.error = String(error.stack || error);
    result.pass = false;
    if (observer) observer.disconnect();
    await fetch(`/done?mode=${mode}`, {method: "POST", body: JSON.stringify(result)});
  }), {once: true});
})();
