// How the agent got to its reply: a panel that is open while it works and folds up when it is done.
// The reader can open and close it at any time, and open each query to see what it asked and got.
// It shows about ten steps and follows the newest. Earlier ones are a scroll up.

import { markdown } from './blocks.js';
import { duration, el, fill, plural, resultTable } from './page.js';

const QUERIES = ['query_metrics', 'run_sql'];
const SHOWN_ROWS = 20; // more are kept, for the agent to use again
const isQuery = (step) => step.type === 'call' && QUERIES.includes(step.tool);
const words = (name) => name.replaceAll('__', ' ').replaceAll('_', ' ');
const list = (names) => (names?.length ? names.map(words).join(', ') : '');
const capital = (text) => text.replace(/^\w/, (letter) => letter.toUpperCase());

// What each tool did, in a line.
const CALLS = {
  open_knowledge: ({ path }) => ['Read', path],
  list_metrics: ({ search }) => ['Looked up metrics', search],
  describe_table: ({ table }) => ['Looked up table', table],
  query_metrics: ({ metrics, group_by: groups }) => ['Queried', list(metrics) + (groups?.length ? ` by ${list(groups)}` : '')],
  run_sql: ({ sql }) => ['Ran SQL', sql?.replace(/\s+/g, ' ')],
  show_chart: ({ title }) => ['Made a chart', title],
  show_table: ({ title }) => ['Made a table', title],
};
const VERDICTS = {
  answer: 'Checked the answer', clarify: 'Checked the question', no_answer: 'Checked that the data cannot answer this',
  retry: 'Checked the answer and went back to fix it',
};

export function stepsPanel(turn) {
  const steps = new Map(); // id => { step, node }
  const items = el('ol', { class: 'steps', tabindex: '0', 'aria-label': 'Steps' });
  const label = el('span', { class: 'work-label' });
  const time = el('span', { class: 'work-time' });
  const panel = el('details', { class: 'work' }, el('summary', {}, label, time), items);
  const started = Date.parse(turn.started_at);
  const below = () => items.scrollHeight - items.scrollTop - items.clientHeight;
  const fade = () => {
    items.classList.toggle('has-earlier', items.scrollTop > 4);
    items.classList.toggle('has-later', below() > 4);
  };
  const toNewest = () => { items.scrollTop = items.scrollHeight; };
  panel.addEventListener('toggle', toNewest);
  items.addEventListener('scroll', fade);
  items.addEventListener('toggle', fade, true); // an opened query changes the length
  let timer = null;

  const running = () => [...steps.values()].map(({ step }) => step).filter((step) => step.status === 'running');

  function describe() {
    if (timer) {
      label.textContent = now(running());
      time.textContent = duration(Date.now() - started);
      return;
    }
    const queries = [...steps.values()].filter(({ step }) => isQuery(step) && step.status === 'done').length;
    label.textContent = `Worked for ${duration(Date.parse(turn.finished_at) - started)}`;
    time.textContent = queries ? plural(queries, 'query', 'queries') : '';
  }

  function add(step) {
    if (!DRAW[step.type]) return; // a saved chat can hold a kind of step there is no longer
    // Someone who scrolled up is reading, so leave them there.
    const follows = below() < 30;
    const before = steps.get(step.id);
    const node = drawStep(step);
    if (before?.node.querySelector('details')?.open) node.querySelector('details').open = true;
    if (before) before.node.replaceWith(node); else items.append(node);
    steps.set(step.id, { step, node });
    if (follows) toNewest();
    fade();
    describe();
  }

  function start() {
    panel.open = true;
    panel.classList.add('is-running');
    timer = setInterval(describe, 1000);
    describe();
  }

  function finish(finished) {
    clearInterval(timer);
    timer = null;
    turn = finished;
    steps.clear();
    fill(items);
    turn.steps.forEach(add);
    panel.classList.remove('is-running');
    panel.open = false;
    panel.hidden = turn.steps.length === 0;
    describe();
  }

  return { panel, add, start, finish, discard: () => clearInterval(timer) };
}

function now(running) {
  const queries = running.filter(isQuery).length;
  if (queries) return `Running ${plural(queries, 'query', 'queries')}`;
  const last = running.at(-1);
  if (last?.type === 'route') return 'Choosing where to look';
  if (last?.type === 'check') return 'Checking the answer';
  if (last?.type === 'call') return last.tool.startsWith('show_') ? 'Drawing' : 'Reading up';
  return 'Thinking';
}

function drawStep(step) {
  const kind = step.status === 'error' ? 'step is-error' : step.status === 'running' ? 'step is-running' : 'step';
  // OpenAI does not always say what a thought was about.
  const nothing = step.type === 'thinking' && step.status === 'done' && !step.text;
  return el('li', { class: `${kind} step-${step.type}`, hidden: nothing }, DRAW[step.type](step));
}

const line = (what, detail, more) => [
  el('span', { class: 'step-what' }, what), detail && el('span', { class: 'step-detail' }, detail),
  more && el('span', { class: 'step-more' }, more),
];

const DRAW = {
  route: ({ domains }) => el('p', {}, line(
    domains ? 'Chose where to look' : 'Choosing where to look',
    domains && (domains.map(capital).join(', ') || 'No area of the knowledge fits'),
  )),
  thinking: ({ text }) => (text ? markdown(text, 'thought') : el('p', {}, line('Thinking'))),
  check: ({ verdict, reason }) => [
    el('p', {}, line(verdict ? VERDICTS[verdict] : 'Checking the answer')),
    reason && el('p', { class: 'muted' }, reason),
  ],
  call: drawCall,
};

function drawCall(step) {
  const { result, error } = step;
  const [what, detail] = (CALLS[step.tool] ?? (() => [`Used ${words(step.tool)}`]))(step.input);
  const outcome = error ? 'failed' : result && plural(result.row_count, result.truncated ? 'row, cut off' : 'row', result.truncated ? 'rows, cut off' : 'rows');
  const seconds = isQuery(step) && step.seconds != null && `${step.seconds.toFixed(2)} s`;
  const head = line(what, detail, [outcome, seconds].filter(Boolean).join(' · '));
  // Opening a file or making a chart has nothing more to show than its line.
  if (!isQuery(step) && !error) return el('p', {}, head);
  return el('details', { class: 'call' }, el('summary', {}, head),
    el('pre', {}, step.input.sql ?? JSON.stringify(step.input, null, 2)),
    // The metric query's own SQL, which the gateway wrote.
    !step.input.sql && result?.sql && el('details', { class: 'call' }, el('summary', {}, 'SQL it became'), el('pre', {}, result.sql)),
    error && el('p', { class: 'problem' }, error),
    result?.rows.length > 0 && resultTable({ ...result, rows: result.rows.slice(0, SHOWN_ROWS) }),
    result?.row_count > SHOWN_ROWS && el('p', { class: 'note' }, `The first ${SHOWN_ROWS} of ${plural(result.row_count, 'row')}.`));
}
