import { hydrateRoot } from 'react-dom/client';
import Stream from './Stream.jsx';

window.__errors_recoverable = [];
window.__hydrate = () => hydrateRoot(document.getElementById('stream'),
  <Stream slow={Promise.resolve('slow part')} slower={Promise.resolve('slower part')} />,
  { onRecoverableError: (error) => window.__errors_recoverable.push(String(error)) });
