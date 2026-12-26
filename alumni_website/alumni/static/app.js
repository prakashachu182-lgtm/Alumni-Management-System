document.querySelectorAll('[data-open]').forEach(b => b.onclick = () => document.getElementById(b.dataset.open).showModal());
document.querySelectorAll('[data-close]').forEach(b => b.onclick = () => b.closest('dialog').close());
document.querySelectorAll('dialog[data-show]').forEach(d => d.showModal());

document.querySelectorAll('[name=employed]').forEach(s => {
  const show = () => {
    for (const [name, when] of [['designation','yes'],['company','yes'],['current_status','no']])
      s.form.elements[name].closest('p').hidden = s.value !== when;
  };
  s.onchange = show;
  show();
});
