// Run unchanged on both sides of selecttext -> tabletext. No external resources.
function runTableTextChecks() {
  const host = document.createElement("div");
  host.style.cssText = "font: 16px monospace; width: 600px;";
  document.body.append(host);
  const target = document.createElement("div");
  host.append(target);
  const results = [];
  const textOnly = value => value.replace(/[\t\n\f\r ]/g, "");
  const describe = value => ({length: value.length, prefix: value.slice(0, 96)});

  function check(name, expected, normalize = value => value) {
    // The previous case has already laid out this node. Reading it after each
    // mutation exercises rebuilding, while the clone starts with fresh boxes.
    target.getBoundingClientRect();
    const actual = target.innerText;
    const outer = target.outerText;
    const wrapped = host.innerText;
    const wrappedOuter = host.outerText;
    const freshHost = host.cloneNode(false);
    const fresh = target.cloneNode(true);
    freshHost.append(fresh);
    document.body.append(freshHost);
    fresh.getBoundingClientRect();
    const freshText = fresh.innerText;
    const freshWrapped = freshHost.innerText;
    freshHost.remove();
    for (const [scope, value, freshValue, outerValue] of [
      ["root query", actual, freshText, outer],
      ["wrapper query", wrapped, freshWrapped, wrappedOuter],
    ]) {
      const expectedMatches = normalize(value) === expected;
      const freshMatches = value === freshValue;
      const outerMatches = value === outerValue;
      results.push({name: scope + ": " + name,
                    expected: describe(expected), actual: describe(value),
                    expectedMatches, freshMatches, outerMatches,
                    pass: expectedMatches && freshMatches && outerMatches});
    }
  }

  target.style.display = "table";
  for (const length of [0, 1, 65536, 1, 0]) {
    target.textContent = "x".repeat(length);
    check("table text length " + length + " at step " + results.length, target.textContent);
  }

  target.textContent = "alpha";
  for (const display of ["block", "table", "inline-table", "block", "table"]) {
    target.style.display = display;
    check("display " + display + " at step " + results.length, "alpha");
  }

  // Updating an existing Text node must invalidate its old empty/whitespace box.
  for (const text of [" ", "beta", "", "gamma", "\u00a0"]) {
    if (!target.firstChild) target.append(document.createTextNode(""));
    target.firstChild.data = text;
    check("text data " + JSON.stringify(text), text === " " ? "" : text);
  }

  target.innerHTML = '<span style="display:table-cell">alpha</span> \n';
  check("unboxed whitespace after cell", "alpha");
  target.lastChild.data = "omega";
  check("whitespace becomes anonymous cell text", "alphaomega", textOnly);
  target.lastChild.data = " \n";
  check("anonymous cell text becomes whitespace", "alpha");
  target.style.whiteSpace = "pre";
  check("unboxed whitespace stays excluded under pre", "alpha");
  target.style.whiteSpace = "normal";

  target.innerHTML = '<span style="display:table-cell">A' +
    '<span style="display:table"><span style="display:table-cell">B</span></span>' +
    '</span><span style="display:table-cell">C</span> \n';
  check("nested table preserves outer content", "ABC", textOnly);
  const outerCell = target.firstChild;
  outerCell.lastChild.remove();
  check("remove nested table", "AC", textOnly);
  const inner = document.createElement("span");
  inner.style.display = "table";
  inner.textContent = "D";
  outerCell.append(inner);
  check("insert nested anonymous cell", "ADC", textOnly);
  target.lastChild.data = "E";
  check("text following nested table and outer cells", "ADCE", textOnly);

  target.replaceChildren(document.createTextNode("one two"));
  for (const width of ["0px", "1px", "10000px", "1px"]) {
    target.style.width = width;
    check("width " + width + " at step " + results.length, "one two");
  }
  target.replaceChildren();
  check("replace all contents with empty", "");

  host.remove();
  return {kind: "tabletext-mutation-and-fresh-layout", results,
          passed: results.filter(row => row.pass).length, total: results.length};
}
