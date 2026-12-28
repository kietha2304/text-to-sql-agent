try {
  if (localStorage.getItem('sidebar') === 'folded') document.documentElement.classList.add('is-folded');
} catch (error) {
  // Without storage it starts open.
}
