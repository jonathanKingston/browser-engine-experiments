// Keep the same fixture for current main and the restoration candidate.
function runSelectTextChecks() {
  const host = document.createElement("div");
  host.style.cssText = "font:16px monospace;width:600px";
  const wrapper = document.createElement("div");
  host.append(wrapper);
  document.body.append(host);
  const results = [];

  function check(name, expected, selectExpected = null) {
    wrapper.getBoundingClientRect();
    const freshHost = host.cloneNode(true);
    document.body.append(freshHost);
    freshHost.getBoundingClientRect();
    const scopes = [
      ["wrapper", wrapper, freshHost.firstChild, expected],
      ["ancestor", host, freshHost, expected],
    ];
    if (selectExpected !== null) {
      scopes.push(["select", wrapper.querySelector("select"),
                   freshHost.querySelector("select"), selectExpected]);
    }
    for (const [scope, node, fresh, want] of scopes) {
      const actual = node.innerText;
      const freshActual = fresh.innerText;
      const outer = node.outerText;
      results.push({name: name + ": " + scope, expected: want, actual,
                    freshActual, outer,
                    pass: actual === want && actual === freshActual && actual === outer});
    }
    freshHost.remove();
  }

  wrapper.innerHTML = "<select><option>A</option><option>B</option></select>";
  const select = wrapper.firstChild;
  check("ordinary dropdown", "A\nB", "A\nB");
  select.firstChild.firstChild.data = "C";
  select.lastChild.firstChild.data = "D";
  check("mutate option text", "C\nD", "C\nD");
  select.replaceChildren();
  check("empty dropdown", "", "");
  for (const length of [1, 65536, 0, 1]) {
    const option = document.createElement("option");
    option.textContent = "x".repeat(length);
    select.replaceChildren(option);
    check("option length " + length, option.textContent, option.textContent);
  }
  select.innerHTML = "<option>A</option><option>B</option>";
  select.multiple = true;
  check("dropdown becomes multiple listbox", "A\nB", "A\nB");
  select.multiple = false;
  check("listbox becomes dropdown", "A\nB", "A\nB");
  select.size = 2;
  check("dropdown becomes sized listbox", "A\nB", "A\nB");
  select.size = 0;
  check("sized listbox becomes dropdown", "A\nB", "A\nB");
  select.innerHTML = '<optgroup label="Group"><option>A</option><option>B</option></optgroup>';
  check("grouped dropdown options", "A\nB", "A\nB");

  wrapper.innerHTML = '<span>before</span><select><option>A</option><option>B</option></select><span>after</span>';
  check("ordinary siblings around dropdown", "before\nA\nB\nafter", "A\nB");
  wrapper.innerHTML = '<select><option>A</option><option>B</option></select><div style="display:none"><option>hidden</option></div><span>after</span>';
  check("select state does not leak to hidden sibling", "A\nB\nafter", "A\nB");
  wrapper.innerHTML = '<option>A</option><option>B</option><span>C</span>';
  check("options outside select", "A\nB\nC");
  wrapper.innerHTML = '<span>A</span><br><span>B</span><div style="display:none">hidden</div>';
  check("non-select text and hidden sibling", "A\nB");
  wrapper.innerHTML = '<table><tr><td><select><option>A</option><option>B</option></select></td><td>C</td></tr></table>';
  check("dropdown inside table cell", "A\nB\n\tC", "A\nB");
  host.remove();
  return {kind: "selecttext-mutation-and-fresh-layout", results,
          passed: results.filter(row => row.pass).length, total: results.length};
}
