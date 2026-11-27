// Ajoute un œil à chaque champ mot de passe de la page :
// un clic affiche le mot de passe, un deuxième clic le masque.
document.addEventListener('DOMContentLoaded', function () {

  // Styles de l'œil (ajoutés ici pour ne pas dépendre de style.css)
  var style = document.createElement('style');
  style.textContent =
    '.champ-mdp{position:relative}' +
    '.champ-mdp input{padding-right:2.75rem}' +
    '.champ-mdp .oeil{position:absolute;top:50%;right:.75rem;transform:translateY(-50%);' +
    'background:none;border:0;padding:0;color:#6b6b80;cursor:pointer;line-height:0}' +
    '.champ-mdp .oeil:hover{color:#7c3aed}';
  document.head.appendChild(style);

  var OEIL = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>';
  var OEIL_BARRE = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>';

  document.querySelectorAll('input[type="password"]').forEach(function (champ) {
    // Si l'œil existe déjà sur ce champ, on ne le refait pas
    if (champ.parentNode.classList.contains('champ-mdp')) return;

    // On entoure le champ d'une boîte pour placer l'œil à l'intérieur, à droite
    var boite = document.createElement('div');
    boite.className = 'champ-mdp';
    champ.parentNode.insertBefore(boite, champ);
    boite.appendChild(champ);

    var bouton = document.createElement('button');
    bouton.type = 'button';            // type="button" : ne soumet pas le formulaire
    bouton.className = 'oeil';
    bouton.innerHTML = OEIL;
    bouton.setAttribute('aria-label', 'Afficher le mot de passe');
    boite.appendChild(bouton);

    bouton.addEventListener('click', function () {
      var visible = champ.type === 'text';
      champ.type = visible ? 'password' : 'text';
      bouton.innerHTML = visible ? OEIL : OEIL_BARRE;
      bouton.setAttribute('aria-label',
        visible ? 'Afficher le mot de passe' : 'Masquer le mot de passe');
    });
  });
});