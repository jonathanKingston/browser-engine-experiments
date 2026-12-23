import { bootstrapApplication, provideClientHydration, withEventReplay } from '@angular/platform-browser';
import { Ssr } from './ssr';

// Clicks made before hydration are replayed, which the steps check.
(window as any).__hydrate = () => bootstrapApplication(Ssr, { providers: [provideClientHydration(withEventReplay())] });
