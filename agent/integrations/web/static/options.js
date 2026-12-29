// Choices the agent offers under a reply: questions it needs answered, or what to ask next.
//
// One list is sent as soon as something is chosen. Several questions get a tab each and are sent
// together from the last tab, as one message with a line for each. "Other" takes any other answer to
// a question. What to ask next has none: the box to ask in is right below.

import { el, fill, icon } from './page.js';

const CHECK = 'M5 13l4 4L19 7';
const UP = 'M12 19V5M6 11l6-6 6 6';

// Returns the element, and a function for when the next message has been sent.
export function optionsCard(block, clarifies, send) {
  // Replies saved before there were tabs hold a single list.
  const questions = block.questions ?? [{ tab: '', question: '', options: block.options }];
  const card = el('section', { class: 'options' });
  if (questions.length > 1) return { card, close: tabs(card, questions, send) };

  const [{ question, options }] = questions;
  const heading = question || (clarifies ? 'Choose one' : 'Explore next');
  const list = choices(heading, options, clarifies, (answer, isFinal) => isFinal && send(answer));
  card.append(list.node);
  // An answer is settled then. What to ask next can still be asked later.
  return { card, close: (message) => clarifies && list.settle(message) };
}

function tabs(card, questions, send) {
  const answers = questions.map(() => '');
  const lists = questions.map(({ question, options }, position) => choices(question, options, true, (answer, isFinal) => {
    answers[position] = answer;
    describe();
    if (isFinal) open(next(position), true);
  }));
  const review = el('dl', { class: 'review' });
  const submit = el('button', { type: 'button', class: 'pill pill-strong', onclick: () => send(questions.map(({ tab }, position) => `${tab}: ${answers[position]}`).join('\n')) }, 'Submit answers');
  const last = el('div', {}, el('h2', {}, 'Your answers'), review, el('div', { class: 'review-end' }, submit));
  const panels = [...lists.map(({ node }) => node), last];
  const heads = [...questions.map(({ tab }) => tab), 'Submit'].map((name, position) => el('button', { type: 'button', role: 'tab', class: 'option-tab', onclick: () => open(position) }, icon(CHECK), name));
  const bar = el('div', { class: 'option-tabs', role: 'tablist', 'aria-label': 'Questions', onkeydown: move }, heads);
  let current = 0;

  // The next question without an answer, or the last tab.
  function next(from) {
    const waiting = answers.map((answer, position) => position).filter((position) => !answers[position]);
    return waiting.find((position) => position > from) ?? waiting[0] ?? questions.length;
  }

  function open(position, moveFocus = false) {
    current = position;
    heads.forEach((head, each) => {
      head.setAttribute('aria-selected', String(each === position));
      head.tabIndex = each === position ? 0 : -1;
      panels[each].hidden = each !== position;
    });
    if (moveFocus) (panels[position].querySelector('button:enabled, input') ?? heads[position]).focus();
  }

  function move({ key }) {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[key];
    const shown = heads.filter((head) => head.isConnected).length;
    if (!step) return;
    open((current + step + shown) % shown);
    heads[current].focus();
  }

  function describe() {
    answers.forEach((answer, position) => heads[position].classList.toggle('is-answered', Boolean(answer)));
    fill(review, questions.flatMap(({ tab }, position) => [el('dt', {}, tab), el('dd', { class: !answers[position] && 'muted' }, answers[position] || 'Not answered yet')]));
    submit.disabled = answers.includes('');
  }

  card.append(bar, ...panels);
  panels.forEach((panel, position) => { panel.setAttribute('role', 'tabpanel'); panel.setAttribute('aria-label', heads[position].textContent); });
  describe();
  open(0);

  return (message) => {
    const lines = message.split('\n');
    questions.forEach(({ tab }, position) => {
      answers[position] = lines.find((line) => line.startsWith(`${tab}: `))?.slice(tab.length + 2) ?? '';
      lists[position].settle(answers[position], true);
    });
    describe();
    heads.at(-1).remove();
    last.remove();
    open(0);
  };
}

// One question with its options. `choose` gets the answer, and whether the user is done with it:
// typing under Other answers already, and Enter ends it.
function choices(heading, options, hasOther, choose) {
  const buttons = options.map(({ label, detail }) => el('button', { type: 'button', class: 'option', onclick: () => { field.value = ''; mark(label); choose(label, true); } },
    el('span', { class: 'option-name' }, label), detail && el('span', { class: 'option-meta' }, detail)));
  const field = el('input', { type: 'text', maxlength: '1000', placeholder: 'Type your own answer', 'aria-label': 'Other', oninput: () => { mark(typed()); choose(typed(), false); } });
  const typed = () => field.value.trim();
  const other = el('form', { class: 'option option-other', onsubmit: (event) => { event.preventDefault(); if (typed()) choose(typed(), true); } },
    el('span', { class: 'option-name' }, 'Other'), field,
    el('button', { type: 'submit', class: 'send', 'aria-label': 'Done' }, icon(UP)));
  other.addEventListener('click', () => field.focus());
  const node = el('div', {}, el('h2', {}, heading), buttons, hasOther && other);

  function mark(answer) {
    const chosen = options.findIndex(({ label }) => label === answer);
    buttons.forEach((button, position) => {
      button.classList.toggle('is-chosen', position === chosen);
      button.setAttribute('aria-pressed', String(position === chosen));
    });
    other.classList.toggle('is-chosen', Boolean(answer) && chosen < 0);
  }

  function settle(answer, showTyped = false) {
    mark(answer);
    buttons.forEach((button) => { button.disabled = true; });
    if (showTyped && other.classList.contains('is-chosen')) {
      field.value = answer;
      field.readOnly = true;
      other.querySelector('.send').remove();
    } else other.remove();
  }
  return { node, settle };
}
