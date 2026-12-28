// The agent's reply: text, charts, tables and options, in the order it chose.

import { canDraw, chartBox } from './chart.js';
import { optionsCard } from './options.js';
import { el, fill, plural, resultTable, table } from './page.js';

// Text formatting only. Links and pictures are left out: the agent has no use for them, and text
// from the data could otherwise make the browser ask another server for something.
const ALLOWED_TAGS = ['p', 'br', 'hr', 'strong', 'em', 'del', 'code', 'pre', 'blockquote', 'ul', 'ol', 'li',
  'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'table', 'thead', 'tbody', 'tr', 'th', 'td'];

export function markdown(source, more = '') {
  if (typeof marked === 'undefined' || typeof DOMPurify === 'undefined') {
    return el('div', { class: `prose plain ${more}` }, source);
  }
  const node = el('div', { class: `prose ${more}` });
  node.append(DOMPurify.sanitize(marked.parse(source), { ALLOWED_TAGS, ALLOWED_ATTR: ['align', 'start'], RETURN_DOM_FRAGMENT: true }));
  for (const each of node.querySelectorAll('table')) {
    const scroll = el('div', { class: 'table-scroll', tabindex: '0' });
    each.replaceWith(scroll);
    each.className = 'data-table';
    scroll.append(each);
  }
  return node;
}

// Returns the elements, a function that lets go of the charts when the chat is closed, and one for
// when the next question has been asked.
export function drawBlocks({ blocks, status }, choose) {
  const discards = [];
  const closes = [];
  const nodes = blocks.map((block) => {
    if (block.type === 'text') return markdown(block.text);
    if (block.type === 'table') return tableCard(block);
    if (block.type === 'options') {
      const { card, close } = optionsCard(block, status === 'clarify', choose);
      closes.push(close);
      return card;
    }
    const { card, discard } = chartCard(block);
    discards.push(discard);
    return card;
  });
  return {
    nodes,
    discard: () => discards.forEach((discard) => discard()),
    close: (question) => closes.forEach((close) => close(question)),
  };
}

const heading = (block, ...more) => el('div', { class: 'card-head' }, el('h2', {}, block.title), ...more);
const cutOff = (block) => block.truncated && el('p', { class: 'note' }, `Only the first ${plural(block.rows.length, 'row')} of the result.`);

function tableCard(block) {
  const headers = block.shown.map(({ column, label, format }) => {
    const position = block.columns.indexOf(column);
    return { label, format, values: block.rows.map((row) => row[position]) };
  });
  return el('section', { class: 'card' }, heading(block), table(headers), cutOff(block));
}

// What the chart calls each column.
function titles(part, found = {}) {
  if (part === null || typeof part !== 'object') return found;
  if (typeof part.field === 'string' && typeof part.title === 'string') found[part.field] ??= part.title;
  Object.values(part).forEach((value) => titles(value, found));
  return found;
}

// A chart with its table twin, which has every value the chart shows.
function chartCard(block) {
  const body = el('div', { class: 'card-body' });
  const toggle = el('button', { type: 'button', class: 'link-button', onclick: () => show(!asTable) });
  const card = el('section', { class: 'card' }, heading(block, toggle), body, cutOff(block));
  let asTable = false;
  let discard = () => {};

  function show(wanted) {
    asTable = wanted;
    discard();
    discard = () => {};
    toggle.textContent = asTable ? 'Show chart' : 'Show table';
    if (asTable) {
      fill(body, resultTable(block, titles(block.spec)));
      return;
    }
    const chart = chartBox(block, (error) => {
      console.error(error);
      fallBack('This chart could not be drawn, so this is its table.');
    });
    discard = chart.discard;
    fill(body, chart.box);
  }

  function fallBack(reason) {
    show(true);
    toggle.hidden = true;
    body.prepend(el('p', { class: 'note' }, reason));
  }

  if (canDraw()) show(false);
  else fallBack('The chart library could not be loaded, so this is the table.');
  return { card, discard: () => discard() };
}
