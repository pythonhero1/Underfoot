import worker from '../src/worker.js'; import schema from '../migrations/0001_init.sql'; import { serve } from './browser.js';
export const handle = serve(worker, schema, 'underfoot', {});
