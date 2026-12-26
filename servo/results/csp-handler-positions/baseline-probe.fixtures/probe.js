// This nonce-authorized external script performs every mutation itself. WebDriver
// only navigates; it never creates a handler or supplies its execution context.
(() => {
  "use strict";
  const mode = new URLSearchParams(location.search).get("mode");
  const violations = [];
  const result = {mode, cases: [], violations, done: false};
  window.positionResults = result;
  document.addEventListener("securitypolicyviolation", event => {
    const match = /^\/\*case:([a-z-]+)\*\//.exec(event.sample);
    violations.push({case: match ? match[1] : event.target.id || null,
      line: event.lineNumber, column: event.columnNumber,
      sourceFile: event.sourceFile, disposition: event.disposition,
      directive: event.effectiveDirective, blockedURI: event.blockedURI,
      sample: event.sample, target: event.target.id || event.target.nodeName});
  });
  const source = name => `/*case:${name}*/this.dataset.executions=String(+(this.dataset.executions||0)+1);this.dataset.lastCase='${name}'`;
  const escapeAttribute = text => text.replaceAll("&", "&amp;").replaceAll('"', "&quot;");
  const markup = name => `<button id="${name}" onclick="${escapeAttribute(source(name))}">${name}</button>`;

  // document.write must run while the document's original parser is active.
  document.write(markup("document-write")); // @position document-write

  const turn = () => new Promise(resolve => setTimeout(resolve, 80));
  const reportsFor = name => violations.filter(report => report.case === name);
  const executions = element => +(element.dataset.executions || 0);
  const equal = (name, actual, expected) => ({name, actual, expected,
    pass: JSON.stringify(actual) === JSON.stringify(expected)});

  async function runCase(name, element, expected, options = {}) {
    const {runs = true, remove = true} = options;
    const before = executions(element);
    await turn();
    const beforeClick = reportsFor(name).length;
    element.click();
    element.click();
    await turn();
    const afterClicks = executions(element);
    const reports = reportsFor(name);
    const checks = [
      equal("reports before first click", beforeClick, 1),
      equal("reports after two clicks", reports.length, 1),
      equal("executions after two clicks", afterClicks - before,
        mode === "report-only" && runs ? 2 : 0),
    ];
    if (mode === "report-only" && runs) {
      checks.push(equal("executed current handler source", element.dataset.lastCase, name));
    }
    for (const [index, report] of reports.entries()) {
      checks.push(equal(`report ${index} line`, report.line, expected.line));
      checks.push({name: `report ${index} column`, actual: report.column,
        expected: expected.columns, pass: expected.columns.includes(report.column)});
      if (expected.sourceFile !== null) {
        checks.push(equal(`report ${index} sourceFile`, report.sourceFile,
          new URL(expected.sourceFile, location.href).href));
      }
      checks.push(equal(`report ${index} disposition`, report.disposition,
        mode === "report-only" ? "report" : "enforce"));
      checks.push(equal(`report ${index} directive`, report.directive, "script-src-attr"));
      checks.push(equal(`report ${index} blocked URI`, report.blockedURI, "inline"));
    }
    if (remove) {
      element.removeAttribute("onclick");
      element.click();
      await turn();
      checks.push(equal("executions after attribute removal", executions(element), afterClicks));
      checks.push(equal("reports after attribute removal", reportsFor(name).length, 1));
      element.remove();
    }
    result.cases.push({name, expected, reports, checks,
      pass: checks.every(check => check.pass)});
  }

  async function run() {
    const expected = await (await fetch("/expected.json")).json();
    // No caller is available for these two original-parser attribute setters.
    for (const name of ["parser-near", "parser-far"]) {
      await runCase(name, document.getElementById(name), expected[name]);
    }
    await runCase("document-write", document.getElementById("document-write"),
      expected["document-write"]);

    let element = document.createElement("button");
    element.id = "set-attribute";
    document.body.append(element);
    element.setAttribute("onclick", source("set-attribute")); // @position set-attribute
    await runCase("set-attribute", element, expected["set-attribute"]);

    let container = document.createElement("div");
    document.body.append(container);
    container.innerHTML = markup("inner-html"); // @position inner-html
    await runCase("inner-html", container.firstChild, expected["inner-html"]);
    container.remove();

    container = document.createElement("div");
    document.body.append(container);
    container.insertAdjacentHTML("beforeend", markup("insert-adjacent-html")); // @position insert-adjacent-html
    await runCase("insert-adjacent-html", container.firstChild, expected["insert-adjacent-html"]);
    container.remove();

    element = document.createElement("button");
    element.id = "replacement-initial";
    document.body.append(element);
    element.setAttribute("onclick", source("replacement-initial")); // @position replacement-initial
    await runCase("replacement-initial", element, expected["replacement-initial"], {remove: false});
    element.id = "replacement-new";
    element.setAttribute("onclick", source("replacement-new")); // @position replacement-new
    await runCase("replacement-new", element, expected["replacement-new"]);

    element = document.createElement("button");
    element.id = "empty";
    document.body.append(element);
    element.setAttribute("onclick", ""); // @position empty
    await runCase("empty", element, expected.empty, {runs: false});

    element = document.createElement("button");
    element.id = "tiny";
    document.body.append(element);
    element.setAttribute("onclick", ";"); // @position tiny
    await runCase("tiny", element, expected.tiny, {runs: false});

    element = document.createElement("button");
    element.id = "newlines";
    document.body.append(element);
    const multiline = source("newlines").replace("this.dataset", "\n\n\nthis.dataset");
    element.setAttribute("onclick", multiline); // @position newlines
    await runCase("newlines", element, expected.newlines);

    element = document.createElement("button");
    element.id = "moderate-long";
    document.body.append(element);
    const longSource = source("moderate-long").replace("this.dataset", `/*${"x".repeat(8192)}*/this.dataset`);
    element.setAttribute("onclick", longSource); // @position moderate-long
    await runCase("moderate-long", element, expected["moderate-long"]);

    element = document.createElement("button");
    element.id = "function-assignment";
    document.body.append(element);
    const countBeforeFunction = violations.length;
    element.onclick = function () { this.dataset.executions = String(executions(this) + 1); };
    element.click();
    element.click();
    element.onclick = null;
    element.click();
    await turn();
    const checks = [equal("function assignment executes twice", executions(element), 2),
      equal("function assignment reports", violations.length - countBeforeFunction, 0)];
    result.cases.push({name: "function-assignment", reports: [], checks,
      pass: checks.every(check => check.pass)});
    element.remove();

    result.checks = [equal("total inline-attribute reports", violations.length, 12),
      equal("every report belongs to a covered case", violations.every(report =>
        result.cases.some(row => row.name === report.case)), true)];
    result.done = true;
    result.pass = result.cases.every(row => row.pass) && result.checks.every(check => check.pass);
    document.getElementById("result").textContent = JSON.stringify(result);
    await fetch(`/done?mode=${mode}`, {method: "POST", body: JSON.stringify(result)});
  }
  document.addEventListener("DOMContentLoaded", () => run().catch(async error => {
    result.done = true;
    result.error = String(error.stack || error);
    result.pass = false;
    await fetch(`/done?mode=${mode}`, {method: "POST", body: JSON.stringify(result)});
  }), {once: true});
})();
