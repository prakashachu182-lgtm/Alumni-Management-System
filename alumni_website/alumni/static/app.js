document.querySelectorAll('[data-open]').forEach(b => b.onclick = () => document.getElementById(b.dataset.open).showModal());
document.querySelectorAll('[data-close]').forEach(b => b.onclick = () => b.closest('dialog').close());
document.querySelectorAll('dialog[data-show]').forEach(d => d.showModal());

document.querySelectorAll('select[name=employed]').forEach(s => {
  const show = () => {
    for (const [name, when] of [['designation','yes'],['company','yes'],['current_status','no']])
      s.form.elements[name].closest('p').hidden = s.value !== when;
  };
  s.onchange = show;
  show();
});

// set-login-button
document.querySelectorAll('form').forEach(f => {
  if (!f.elements.register_no || !f.elements.username) return;
  const rows = ['username','password','password2'].map(n => f.elements[n].closest('p'));
  const b = document.createElement('button');
  b.type = 'button'; b.className = 'mint'; b.textContent = 'Set username & password';
  rows[0].before(b);
  const open = () => { rows.forEach(r => r.hidden = false); b.hidden = true; };
  b.onclick = open;
  rows.forEach(r => { r.hidden = true; r.querySelector('input').addEventListener('invalid', open); });
  if (rows.some(r => r.querySelector('input').value || r.previousElementSibling?.classList.contains('errorlist'))) open();
});

// employed-radio
(() => {
  const radios = document.querySelectorAll('input[type=radio][name=employed]');
  if (!radios.length) return;
  const show = () => {
    const value = [...radios].find(r => r.checked)?.value;
    for (const [name, when] of [['designation','yes'],['company','yes'],['current_status','no']])
      radios[0].form.elements[name].closest('.field').hidden = value !== when;
  };
  radios.forEach(r => r.onchange = show);
  show();
})();
