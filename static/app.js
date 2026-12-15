const chatForm = document.querySelector('#chat-form');
const messageInput = document.querySelector('#message-input');
const sendButton = document.querySelector('#send-button');
const messages = document.querySelector('#chat-messages');
const menuList = document.querySelector('#menu-list');
const menuGrid = document.querySelector('#menu-grid');
const menuFilters = document.querySelector('#menu-filters');
const menuSearch = document.querySelector('#menu-search');
const menuEmpty = document.querySelector('#menu-empty');
const clearButton = document.querySelector('#clear-chat');
let menuItems = [];
let selectedCategory = 'all';
let isSending = false;

function timeLabel() {
  return new Intl.DateTimeFormat([], { hour: 'numeric', minute: '2-digit' }).format(new Date());
}

function addMessage(text, role) {
  const row = document.createElement('div');
  row.className = `message-row ${role === 'user' ? 'user-row' : 'bot-row'}`;
  const avatar = document.createElement('div');
  avatar.className = 'message-avatar';
  avatar.setAttribute('aria-hidden', 'true');
  avatar.textContent = role === 'user' ? '☺' : '✳';
  const bubble = document.createElement('div');
  bubble.className = `message-bubble ${role === 'user' ? 'user-bubble' : 'bot-bubble'}`;
  const copy = document.createElement('p');
  copy.textContent = text;
  const time = document.createElement('time');
  time.className = 'message-time';
  time.dateTime = new Date().toISOString();
  time.textContent = timeLabel();
  bubble.append(copy, time);
  row.append(avatar, bubble);
  messages.append(row);
  messages.scrollTop = messages.scrollHeight;
  return row;
}

function showTyping() {
  const row = document.createElement('div');
  row.className = 'message-row bot-row typing-row';
  row.setAttribute('role', 'status');
  row.setAttribute('aria-label', 'Canteen buddy is typing');
  const avatar = document.createElement('div');
  avatar.className = 'message-avatar';
  avatar.textContent = '✳';
  const bubble = document.createElement('div');
  bubble.className = 'message-bubble bot-bubble';
  const dots = document.createElement('div');
  dots.className = 'typing-dots';
  dots.setAttribute('aria-hidden', 'true');
  for (let index = 0; index < 3; index += 1) dots.append(document.createElement('span'));
  bubble.append(dots);
  row.append(avatar, bubble);
  messages.append(row);
  messages.scrollTop = messages.scrollHeight;
  return row;
}

function resetChat() {
  messages.replaceChildren();
  addMessage('Welcome! 👋 Ask me about a menu item, its listed price, meal categories, or canteen FAQs. I’ll let you know when something hasn’t been confirmed.', 'bot');
  messageInput.focus();
}

async function ask(question) {
  const cleanQuestion = question.trim();
  if (!cleanQuestion || isSending) return;

  isSending = true;
  addMessage(cleanQuestion, 'user');
  messageInput.value = '';
  sendButton.disabled = true;
  clearButton.disabled = true;
  const typing = showTyping();

  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
      body: JSON.stringify({ message: cleanQuestion }),
    });
    const data = await response.json();
    typing.remove();
    if (!response.ok) throw new Error(data.error || 'Something went wrong. Please try again.');
    if (typeof data.reply !== 'string' || !data.reply.trim()) throw new Error('I couldn’t prepare an answer just now. Please try again.');
    addMessage(data.reply, 'bot');
  } catch (error) {
    typing.remove();
    addMessage(error.message || 'I couldn’t connect just now. Please try again in a moment.', 'bot');
  } finally {
    isSending = false;
    sendButton.disabled = false;
    clearButton.disabled = false;
    messageInput.focus();
  }
}

function makeHighlight(item) {
  const row = document.createElement('article');
  row.className = 'highlight-item';
  const icon = document.createElement('span');
  icon.className = 'highlight-emoji';
  icon.textContent = item.emoji || '🍽️';
  const details = document.createElement('div');
  details.className = 'highlight-details';
  const name = document.createElement('strong');
  name.textContent = item.name;
  const category = document.createElement('span');
  category.textContent = item.category;
  const price = document.createElement('b');
  price.textContent = `₹${item.price}`;
  details.append(name, category);
  row.append(icon, details, price);
  return row;
}

function renderHighlights(items) {
  const preferred = ['Chicken Biriyani', 'Masala Dosa', 'Shawaya Mandhi (Quarter)', 'Triple Chocolate Waffle', 'Fresh Lime Juice', 'Paneer Makhani'];
  const highlights = preferred.map((name) => items.find((item) => item.name === name)).filter(Boolean);
  menuList.replaceChildren(...highlights.map(makeHighlight));
}

function renderFilters() {
  const categories = [...new Set(menuItems.map((item) => item.category))];
  const buttons = ['all', ...categories].map((category) => {
    const button = document.createElement('button');
    button.className = `filter-chip${selectedCategory === category ? ' selected' : ''}`;
    button.type = 'button';
    button.dataset.category = category;
    button.textContent = category === 'all' ? 'Everything' : category;
    button.setAttribute('aria-pressed', String(selectedCategory === category));
    return button;
  });
  menuFilters.replaceChildren(...buttons);
}

function makeMenuCard(item) {
  const card = document.createElement('article');
  card.className = 'menu-card';
  const art = document.createElement('div');
  art.className = 'menu-card-art';
  art.setAttribute('aria-hidden', 'true');
  art.textContent = item.emoji || '🍽️';
  const category = document.createElement('span');
  category.className = 'menu-card-category';
  category.textContent = item.category;
  const name = document.createElement('h3');
  name.textContent = item.name;
  const footer = document.createElement('div');
  footer.className = 'menu-card-footer';
  const price = document.createElement('strong');
  price.textContent = `₹${item.price}`;
  const askButton = document.createElement('button');
  askButton.type = 'button';
  askButton.className = 'ask-item-button';
  askButton.textContent = 'Ask buddy ↗';
  askButton.addEventListener('click', () => {
    document.querySelector('#chat').scrollIntoView({ behavior: 'smooth', block: 'center' });
    ask(`What is the price of ${item.name}?`);
  });
  const note = document.createElement('p');
  note.className = 'availability-note';
  note.textContent = 'Live availability not confirmed';
  footer.append(price, askButton);
  card.append(art, category, name, footer, note);
  return card;
}

function renderMenu() {
  const query = menuSearch.value.trim().toLocaleLowerCase();
  const filtered = menuItems.filter((item) => {
    const matchesCategory = selectedCategory === 'all' || item.category === selectedCategory;
    const matchesSearch = `${item.name} ${item.category}`.toLocaleLowerCase().includes(query);
    return matchesCategory && matchesSearch;
  });
  menuGrid.replaceChildren(...filtered.map(makeMenuCard));
  menuEmpty.hidden = filtered.length !== 0;
}

async function loadMenu() {
  try {
    const response = await fetch('/api/menu', { headers: { 'Accept': 'application/json' } });
    if (!response.ok) throw new Error('Menu unavailable');
    const data = await response.json();
    if (!Array.isArray(data.items)) throw new Error('Menu response was incomplete');
    menuItems = data.items;
    renderHighlights(menuItems);
    renderFilters();
    renderMenu();
  } catch {
    menuList.textContent = 'Menu favourites are taking a little break. Please try again shortly.';
    menuList.classList.add('menu-loading');
    menuGrid.replaceChildren();
    menuEmpty.hidden = false;
    menuEmpty.textContent = 'The menu could not load just now. Please refresh to try again.';
  }
}

chatForm.addEventListener('submit', (event) => {
  event.preventDefault();
  ask(messageInput.value);
});

document.querySelectorAll('[data-question]').forEach((button) => {
  button.addEventListener('click', () => ask(button.dataset.question || ''));
});

menuFilters.addEventListener('click', (event) => {
  const button = event.target.closest('[data-category]');
  if (!button) return;
  selectedCategory = button.dataset.category;
  renderFilters();
  renderMenu();
});

menuSearch.addEventListener('input', renderMenu);
clearButton.addEventListener('click', resetChat);
document.querySelector('#floating-chat').addEventListener('click', () => {
  document.querySelector('#chat').scrollIntoView({ behavior: 'smooth', block: 'center' });
  messageInput.focus({ preventScroll: true });
});

resetChat();
loadMenu();
