// Serveur de la voix du banc JAWS. La voix « Bocoup Automation Voice » (voix SAPI 5 libre, licence MIT, voir
// installer_voix.ps1) ne fait aucun son : chaque morceau de texte qu'un lecteur d'écran lui donne à dire arrive ici, par
// le canal nommé \\.\pipe\my_pipe, sous la forme « speech:<texte> » (ou « lifecycle:… », « internalError:… »).
// Chaque message est ajouté, avec l'heure en millisecondes, au fichier donné (une ligne JSON par message), que le pilote
// (lire_jaws.py) relit après chaque touche.
// Usage : node serveur_voix.js <fichier.jsonl>
'use strict';
const net = require('net');
const fs = require('fs');

const FICHIER = process.argv[2] || 'parole.jsonl';
const CANAL = '\\\\?\\pipe\\my_pipe';

const serveur = net.createServer(socket => {
  const morceaux = [];
  socket.on('data', b => morceaux.push(b));
  socket.on('end', () => {
    const brut = Buffer.concat(morceaux).toString('utf8');
    const m = brut.match(/^(lifecycle|speech|internalError):([\s\S]*)$/);
    const ligne = { t: Date.now(), type: m ? m[1] : 'inconnu', texte: m ? m[2] : brut };
    fs.appendFileSync(FICHIER, JSON.stringify(ligne) + '\n');
  });
  socket.on('error', () => {});
});

// writableAll : le lecteur d'écran, lancé sans droits d'administrateur, doit pouvoir écrire dans le canal
serveur.listen({ path: CANAL, writableAll: true }, () => console.log(`serveur de la voix : à l'écoute sur ${CANAL}, vers ${FICHIER}`));
serveur.on('error', e => { console.error(`serveur de la voix : ${e}`); process.exit(1); });
