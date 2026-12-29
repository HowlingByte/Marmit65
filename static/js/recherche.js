// Recherche de la version statique (GitHub Pages) : la page contient toutes
// les recettes, on ne garde que celles qui correspondent à la recherche.
(function () {
    // Ignore les majuscules et les accents
    function normaliser(texte) {
        return texte.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    }

    var recherche = new URLSearchParams(window.location.search).get('recette') || '';

    // Début de l'ester egg
    if (['apple', '🍎', 'pomme'].includes(recherche.toLowerCase())) {
        window.location.replace('https://apple.com');
        return;
    }
    // Fin de l'ester egg

    document.title = '"' + recherche + '" - Marmit@';
    document.querySelector('main h3').textContent = 'Résultats de la recherche pour "' + recherche + '"';

    var motsCles = normaliser(recherche).split(/\s+/);
    var grille = document.querySelector('.grid-container');
    grille.querySelectorAll('a').forEach(function (lien) {
        var nom = normaliser(lien.querySelector('.grid-item-text').textContent);
        if (!motsCles.every(function (mot) { return nom.includes(mot); })) {
            lien.remove();
        }
    });

    if (!grille.querySelector('a')) {
        grille.outerHTML = '<div class="content"><p><span class="bigger">Aucun résultat</span></p></div>';
    }
})();
