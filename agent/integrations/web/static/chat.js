// The chat: the list of past ones, the open one, and the box to ask in.

import { drawBlocks } from './blocks.js';
import { byId, el, fill, icon } from './page.js';
import { stepsPanel } from './steps.js';

const EXAMPLES = [
  ['How did sales develop over the last 12 months?', 'A trend'],
  ['Which market has the highest cancellation rate, and what drives it?', 'A comparison, with a reason'],
  ['Compare orders, sales and average order value by market for last month', 'Several figures side by side'],
  ['How does ad spend compare with the sales it brings, by campaign type?', 'Two measures together'],
  ['Which product categories grew the most this quarter?', 'A ranking'],
  ['What is the difference between sales and revenue?', 'A definition'],
];
const NARROW = matchMedia('(max-width: 860px)');

let chat = null; // the open chat's id, or null for a new one
let shown = []; // the turns on the page
let events = null; // where the running answer comes from
let runningTurn = null;
let opening = 0; // counts openings, to ignore an answer to an earlier one

class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === 'string' ? detail : `The request failed (${status}).`);
    this.status = status;
  }
}

async function ask(path, options = {}) {
  let response;
  try {
    response = await fetch(path, options);
  } catch (error) {
    throw new ApiError(0, 'The server cannot be reached. Is it still running?');
  }
  const body = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(response.status, body?.detail);
  return body;
}

const say = (message = '') => { byId('composer-note').textContent = message; };

// --------------------------------------------------------- list of chats

async function listChats() {
  const chats = await ask('/api/conversations');
  fill(byId('chats'), chats.map(({ id, title }) => {
    const link = el('a', { href: `/c/${id}`, title, 'aria-current': id === chat && 'page' }, title);
    link.addEventListener('click', (event) => follow(event, () => openChat(id)));
    const remove = el('button', { type: 'button', class: 'icon-button', 'aria-label': `Delete ${title}`, title: 'Delete', onclick: () => deleteChat(id, title) },
      icon('M5 7h14M10 7V5h4v2M7 7l1 12h8l1-12'));
    return el('div', { class: 'chat-link' }, link, remove);
  }));
}

// With a modifier key a link opens in a new browser tab, as any link does.
function follow(event, open) {
  if (event.metaKey || event.ctrlKey || event.shiftKey) return;
  event.preventDefault();
  document.documentElement.classList.remove('is-opened');
  open();
}

function deleteChat(id, title) {
  const dialog = byId('delete-dialog');
  byId('delete-text').textContent = `“${title}” and its answers will be gone for good.`;
  dialog.returnValue = '';
  dialog.onclose = async () => {
    if (dialog.returnValue !== 'delete') return;
    try {
      await ask(`/api/conversations/${id}`, { method: 'DELETE' });
      if (id === chat) newChat();
      await listChats();
    } catch (error) {
      say(error.message);
    }
  };
  dialog.showModal();
}

// ------------------------------------------------------------- one chat

function clear() {
  events?.close();
  events = null;
  setRunning(null);
  shown.forEach((turn) => turn.discard());
  shown = [];
  fill(byId('turns'));
  say();
}

function setChat(id, title, { remember }) {
  chat = id;
  const path = id ? `/c/${id}` : '/';
  if (remember && location.pathname !== path) history.pushState(null, '', path);
  document.title = title ? `${title} · Analytics agent` : 'Analytics agent';
  byId('chat-title').textContent = title ?? '';
  byId('chat-head').hidden = !id;
  byId('chooser').hidden = Boolean(id);
  for (const link of byId('chats').querySelectorAll('a')) {
    if (link.pathname === path) link.setAttribute('aria-current', 'page'); else link.removeAttribute('aria-current');
  }
}

function newChat({ remember = true } = {}) {
  opening += 1;
  clear();
  setChat(null, null, { remember });
  byId('question').focus();
}

async function openChat(id, { remember = true } = {}) {
  const mine = ++opening;
  try {
    const found = await ask(`/api/conversations/${id}`);
    if (mine !== opening) return;
    clear();
    setChat(id, found.title, { remember });
    found.turns.forEach(addTurn);
    scrollTo(0, document.body.scrollHeight);
  } catch (error) {
    if (mine !== opening) return;
    newChat({ remember: false });
    say(error.message);
  }
}

function addTurn(turn) {
  const view = drawTurn(turn);
  shown.at(-1)?.close(turn.question);
  shown.push(view);
  byId('turns').append(view.node);
  if (turn.status === 'running') watch(turn, view);
  return view;
}

function drawTurn(turn) {
  const steps = stepsPanel(turn);
  const reply = el('div', { class: 'reply' });
  const node = el('article', { class: 'turn' }, el('div', { class: 'question' }, turn.question), steps.panel, reply);
  let drawn = null;

  function finish(finished) {
    steps.finish(finished);
    drawn = drawBlocks(finished, send);
    fill(reply, ENDINGS[finished.status]?.(finished) ?? drawn.nodes);
  }

  if (turn.status === 'running') steps.start(); else finish(turn);
  return {
    node, addStep: steps.add, finish,
    close: (question) => drawn?.close(question),
    discard: () => { steps.discard(); drawn?.discard(); },
  };
}

const again = (turn) => el('button', { type: 'button', class: 'link-button', onclick: () => send(turn.question) }, 'Ask again');
const ENDINGS = {
  stopped: (turn) => el('p', { class: 'muted' }, 'You stopped this answer. ', again(turn)),
  failed: (turn) => el('p', { class: 'problem' }, turn.blocks.map((block) => block.text).join(' '), ' ', again(turn)),
};

// ----------------------------------------------------- asking and waiting

function setRunning(turnId) {
  runningTurn = turnId;
  byId('stop').hidden = !turnId;
  byId('send').hidden = Boolean(turnId);
  byId('turns').classList.toggle('is-answering', Boolean(turnId));
}

const atBottom = () => innerHeight + scrollY > document.body.scrollHeight - 120;

// The server sends every step so far, then new ones as they happen, then the finished turn. After a
// lost connection the browser asks again by itself and gets them from the start.
function watch(turn, view) {
  setRunning(turn.id);
  const source = events = new EventSource(`/api/turns/${turn.id}/events`);
  source.onmessage = ({ data }) => {
    const event = JSON.parse(data);
    const wasAtBottom = atBottom();
    if (event.step) {
      view.addStep(event.step);
      if (wasAtBottom) scrollTo(0, document.body.scrollHeight);
      return;
    }
    source.close();
    setRunning(null);
    say();
    if (!event.turn) { newChat(); return; } // deleted in another window
    view.finish(event.turn);
    // From the question down, not from the end of a long reply.
    if (wasAtBottom) view.node.scrollIntoView({ block: 'start' });
    listChats().catch(() => {});
  };
  source.onopen = () => say();
  source.onerror = () => {
    say(source.readyState === EventSource.CLOSED ? 'This answer cannot be followed any more. Reload the page.' : 'The server cannot be reached. Trying again…');
  };
}

async function send(question) {
  if (runningTurn || !question.trim()) return;
  const box = byId('question');
  setRunning('sending');
  say();
  try {
    const turn = await ask('/api/turns', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, conversation_id: chat }),
    });
    if (box.value === question) { // not when an option was chosen: the box may hold a draft
      box.value = '';
      fit(box);
    }
    if (!chat) setChat(turn.conversation_id, question, { remember: true });
    addTurn(turn);
    scrollTo(0, document.body.scrollHeight);
    await listChats();
  } catch (error) {
    if (runningTurn === 'sending') setRunning(null);
    say(error.message);
  }
}

function fit(box) {
  box.style.height = 'auto';
  box.style.height = `${box.scrollHeight}px`;
}

// ----------------------------------------------------------------- setup

function foldSidebar(folded) {
  document.documentElement.classList.toggle('is-folded', folded);
  try {
    localStorage.setItem('sidebar', folded ? 'folded' : 'open');
  } catch (error) {
    // Without storage it folds for this page only.
  }
}

// On a narrow window the sidebar is a bar at the top, and the button opens the list under it.
function setUpSidebar() {
  const root = document.documentElement.classList;
  const toggle = byId('sidebar-toggle');
  const describe = () => {
    const open = NARROW.matches ? root.contains('is-opened') : !root.contains('is-folded');
    const label = NARROW.matches ? `${open ? 'Hide' : 'Show'} your chats` : `${open ? 'Fold' : 'Open'} the sidebar`;
    toggle.setAttribute('aria-expanded', String(open));
    toggle.setAttribute('aria-label', label);
    toggle.title = label;
  };
  toggle.addEventListener('click', () => {
    if (NARROW.matches) root.toggle('is-opened'); else foldSidebar(!root.contains('is-folded'));
    describe();
  });
  NARROW.addEventListener('change', describe);
  describe();
}

function setUpComposer() {
  const box = byId('question');
  box.addEventListener('input', () => fit(box));
  box.addEventListener('keydown', (event) => {
    // While a word is being composed, as in Vietnamese or Japanese typing, Enter ends the word.
    if (event.key !== 'Enter' || event.shiftKey || event.isComposing) return;
    event.preventDefault();
    send(box.value);
  });
  byId('composer').addEventListener('submit', (event) => { event.preventDefault(); send(box.value); });
  byId('stop').addEventListener('click', () => ask(`/api/turns/${runningTurn}/stop`, { method: 'POST' }).catch((error) => say(error.message)));
  fill(byId('examples'), EXAMPLES.map(([question, kind]) => el('li', {}, el('button', { type: 'button', onclick: () => send(question) },
    el('span', { class: 'option-name' }, question), el('span', { class: 'option-meta' }, kind)))));
}

function openFromAddress() {
  const id = location.pathname.match(/^\/c\/([\w-]+)$/)?.[1];
  if (id) openChat(id, { remember: false }); else newChat({ remember: false });
}

setUpSidebar();
setUpComposer();
for (const link of [byId('new-chat'), document.querySelector('.brand')]) {
  link.addEventListener('click', (event) => follow(event, () => newChat()));
}
addEventListener('popstate', openFromAddress);
openFromAddress();
listChats().catch((error) => say(error.message));
