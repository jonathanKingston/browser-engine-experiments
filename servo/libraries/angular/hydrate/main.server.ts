import { bootstrapApplication, provideClientHydration, withEventReplay, type BootstrapContext } from '@angular/platform-browser';
import { provideServerRendering, withRoutes, RenderMode } from '@angular/ssr';
import { Ssr } from './ssr';

export default (context: BootstrapContext) => bootstrapApplication(Ssr, {
  providers: [
    provideServerRendering(withRoutes([{ path: '**', renderMode: RenderMode.Prerender }])),
    provideClientHydration(withEventReplay()),
  ],
}, context);
