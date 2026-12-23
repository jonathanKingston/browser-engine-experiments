// Build the apps from their lockfiles into .runs/libraries. Usage:
//   node servo/libraries/build.mjs [--install] [react vue svelte angular jquery react-dev ...]
import { spawnSync } from 'node:child_process';
import { cpSync, existsSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const output = path.resolve(here, '../../.runs/libraries');
const ALL = ['react', 'react-dev', 'vue', 'vue-dev', 'svelte', 'svelte-dev', 'jquery', 'angular', 'angular-dev'];

function run(command, args, cwd) {
  const env = { ...process.env, NG_CLI_ANALYTICS: 'false', CI: '1' };
  if (spawnSync(command, args, { cwd, env, stdio: 'inherit' }).status !== 0) {
    throw new Error(`${command} ${args.join(' ')} failed in ${cwd}`);
  }
}

async function viteApp(name, dev, root, out) {
  const load = (id) => import(pathToFileURL(createRequire(path.join(root, 'x.js')).resolve(id)));
  const { build } = await load('vite');
  const plugins = {
    react: async () => [(await load('@vitejs/plugin-react')).default()],
    vue: async () => [(await load('@vitejs/plugin-vue')).default({
      template: { compilerOptions: { isCustomElement: (tag) => ['x-counter', 'lib-widget'].includes(tag) } },
    })],
    svelte: async () => [(await load('@sveltejs/vite-plugin-svelte')).svelte({
      compilerOptions: { dev },
      dynamicCompileOptions: ({ filename }) =>
        (filename.endsWith('Widget.svelte') ? { customElement: true } : undefined),
    })],
    jquery: async () => [],
  };
  const inputs = ['index.html', 'hydrate.html', 'stream.html'].filter((f) => existsSync(path.join(root, f)));
  const mode = dev ? 'development' : 'production';
  process.env.NODE_ENV = mode;
  const shared = {
    root, base: `/${path.basename(out)}/`, mode, configFile: false, logLevel: 'warn',
    define: {
      'import.meta.env.DEV_BUILD': String(dev),
      __VUE_OPTIONS_API__: 'true', __VUE_PROD_DEVTOOLS__: 'false',
      __VUE_PROD_HYDRATION_MISMATCH_DETAILS__: String(dev),
    },
  };
  await build({
    ...shared, plugins: await plugins[name](),
    build: {
      outDir: out, emptyOutDir: true, minify: !dev,
      // Some module names include "lazy" so that the test server can delay them.
      rolldownOptions: { input: inputs.map((f) => path.join(root, f)) },
    },
  });
  const server = ['server.jsx', 'server.js'].find((f) => existsSync(path.join(root, 'src', f)));
  if (!server) return;
  const temporary = `${out}-server`;
  await build({
    ...shared, plugins: await plugins[name](), ssr: { noExternal: true },
    build: { outDir: temporary, emptyOutDir: true, ssr: path.join(root, 'src', server), minify: false,
      rolldownOptions: { output: { entryFileNames: 'server.mjs' } } },
  });
  const { render, chunks } = await import(`${pathToFileURL(path.join(temporary, 'server.mjs'))}?${Date.now()}`);
  const page = path.join(out, 'hydrate.html');
  const html = await render();
  writeFileSync(page, readFileSync(page, 'utf8').replace('<!--ssr-->', () => html));
  if (chunks) writeFileSync(path.join(out, 'stream.json'), JSON.stringify(await chunks()));
  rmSync(temporary, { recursive: true });
}

function angularApp(dev, root, out) {
  const configuration = dev ? 'development' : 'production';
  for (const project of ['app', 'hydrate']) {
    run('npx', ['ng', 'build', project, '--configuration', configuration,
      '--base-href', `/${path.basename(out)}/${project === 'app' ? '' : 'hydrate/'}`], root);
  }
  rmSync(out, { recursive: true, force: true });
  cpSync(path.join(root, 'dist/app/browser'), out, { recursive: true });
  cpSync(path.join(root, 'dist/hydrate/browser'), path.join(out, 'hydrate'), { recursive: true });
  cpSync(path.join(out, 'hydrate/index.html'), path.join(out, 'hydrate.html'));
}

const names = process.argv.slice(2).filter((arg) => !arg.startsWith('--'));
const targets = names.length ? names : ALL;
if (process.argv.includes('--install')) {
  for (const name of new Set(targets.map((t) => t.replace('-dev', '')))) {
    run('npm', ['ci', '--no-audit', '--no-fund'], path.join(here, name));
  }
}
for (const target of targets) {
  if (!ALL.includes(target)) throw new Error(`Unknown app ${target}`);
  const name = target.replace('-dev', '');
  const [dev, root, out] = [target !== name, path.join(here, name), path.join(output, target)];
  if (name === 'angular') angularApp(dev, root, out);
  else await viteApp(name, dev, root, out);
  console.log(`Built ${target}`);
}
// React's server renderer leaves a MessageChannel open, which keeps Node running.
process.exit(0);
