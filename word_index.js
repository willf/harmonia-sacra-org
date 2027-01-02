const search = document.getElementById('word-filter');
const common = document.getElementById('show-common');
const groups = document.querySelectorAll('.word-group');
const words = Array.from(document.querySelectorAll('.words li'), item => ({
  item,
  key: item.querySelector('a').textContent
}));

function filterWords() {
  const query = search ? search.value.trim().toLowerCase().replace(/'/g, '’').replace(/^’/, '') : '';
  document.getElementById('main').classList.toggle('hide-common', !common.checked && !query);
  if (!search) return;

  for (const {item, key} of words) {
    item.hidden = !key.startsWith(query);
  }
  for (const group of groups) {
    group.hidden = !group.querySelector('li:not([hidden])');
  }
  document.getElementById('no-words').hidden = Array.from(groups).some(group => !group.hidden);
  document.querySelector('.alphabet').hidden = Boolean(query);
}

document.getElementById('common-toggle').hidden = false;
common.addEventListener('change', filterWords);
if (search) {
  document.getElementById('word-search').hidden = false;
  search.addEventListener('input', filterWords);
}
window.addEventListener('pageshow', filterWords);
function revealLinkedWord() {
  const id = location.hash.slice(1);
  if (!id.startsWith('word-')) return;
  const target = document.getElementById(decodeURIComponent(id));
  if (target && target.classList.contains('common')) {
    common.checked = true;
    filterWords();
    target.scrollIntoView();
  }
}

window.addEventListener('hashchange', revealLinkedWord);
window.addEventListener('load', revealLinkedWord);
filterWords();
revealLinkedWord();
