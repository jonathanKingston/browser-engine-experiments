import { hydrateRoot } from 'react-dom/client';
import Ssr from './Ssr.jsx';

window.__errors_recoverable = [];
window.__hydrate = () => hydrateRoot(document.getElementById('ssr'), <Ssr />, {
  onRecoverableError: (error) => window.__errors_recoverable.push(String(error)),
});
