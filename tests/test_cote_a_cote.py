"""Essais de cote_a_cote.py sur des relevés fabriqués, avec des différences posées exprès.

Lancer depuis la racine du dépôt : python3 -I -m unittest discover -s tests -v
Réponse attendue : « OK » à la fin, et aucun « FAIL ».
"""
import importlib.util
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('cote_a_cote', RACINE / 'cote_a_cote.py')
cac = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cac)

H = '2026-12-12 10:00:00.000'


def ecrire(dossier, chemin, lignes):
    f = Path(dossier) / chemin
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text('\n'.join(lignes) + '\n', encoding='utf-8')


def fabriquer(d):
    """Une page réelle (exemple.org/p) et la page d'essai fautes.html, lues par les cinq lecteurs."""
    p = 'https://exemple.org/p'
    # page 1 : « Titre C » est de niveau 3 pour JAWS et VoiceOver sur iPhone, de niveau 2 pour NVDA (différence posée) ;
    # VoiceOver sur Mac et TalkBack ne l'ont pas ; VoiceOver sur iPhone coupe « Titre A » en deux arrêts
    ecrire(d, 'banc-jaws-resultats-chiffres-1/sortie/01_p/jaws_titres.txt', [
        f'=== jaws : {p} : touche H (titre suivant) ===', '1\tTitre A heading level 1', '2\tTitre B heading level 2',
        '3\tTitre C heading level 3', '4\twrapping to top | Titre A heading level 1'])
    ecrire(d, 'banc-jaws-resultats-chiffres-1/sortie/01_p/jaws_tabulation.txt', [
        f'=== jaws : {p} : touche Tab, 60 fois au plus ===', '1\tAller au contenu same page link'])
    ecrire(d, 'banc-nvda-resultats-chiffres-1/sortie/01_p/nvda_titres.txt', [
        f'=== nvda : {p} : titre suivant ===', '1\tmain landmark, Titre A, heading, level 1',
        '2\tTitre B, heading, level 2', '3\tTitre C, , heading, level 2'])
    ecrire(d, 'banc-voiceover-resultats-chiffres-1/sortie/01_p/voiceover_titres.txt', [
        f'=== voiceover : {p} : titre suivant ===', '1\theading level 1 Titre A 2 items', '2\theading level 2 Titre B'])
    ecrire(d, 'banc-talkback-resultats-chiffres-1/sortie/01_p/talkback.txt', [
        f'=== page 01_p : {p} ===', 'Web View', '=== geste 4 ===', 'Titre A  heading 1', 'Double-tap to activate',
        '=== geste 4 ===', 'Titre B, heading 2', 'Une image, graphic'])
    ios = 'banc-voiceover-ios-resultats-chiffres-1/sortie'
    # page 3 : VoiceOver sur iPhone n'en a retenu aucun essai (« aucun ») ; ses deux essais refaits ne comptent pas
    ecrire(d, f'{ios}/retenus.txt', [f'01\t2\t{p}', '02\t1\thttp://127.0.0.1:8765/fautes.html',
                                     '03\taucun\thttps://exemple.org/q'])
    for k in (1, 2):
        ecrire(d, f'{ios}/complet/Test_03_{k}/03_voiceover_ios_complet.txt', [
            '=== voiceover-ios : https://exemple.org/q : élément suivant ===', f'1\t{H}\tBesoin d’aide ? En-tête'])
    ecrire(d, f'{ios}/complet/Test_01_2/01_voiceover_ios_complet.txt', [
        f'=== voiceover-ios : {p} : élément suivant (balayage vers la droite), 60 fois au plus ===',
        f'1\t{H}\tTitre Niveau d’en-tête 1', f'2\t{H}\tA Niveau d’en-tête 1',
        f"3\t{H}\tTitre B Niveau d’en-tê\t[phrase entière, d'après la demande de parole de VoiceOver : « Titre B Niveau d’en-tête 2 »]",
        f'4\t{H}\tTitre C Niveau d’en-tête 3', f'5\t{H}\tConseil sur mesure', 'pour votre équipe Lien'])
    # un essai pas retenu, et un relevé brut (coupé) : à ignorer
    ecrire(d, f'{ios}/complet/Test_01_1/01_voiceover_ios_complet.txt', [
        f'=== voiceover-ios : {p} : élément suivant ===', f'1\t{H}\tLeurre pas retenu Niveau d’en-tête 1'])
    ecrire(d, f'{ios}/pieces/Test_01_2/ABC.txt', [
        f'=== voiceover-ios : {p} : élément suivant ===', f'1\t{H}\tLeurre brut Niveau d’en-tête 1'])
    # page 3 (cas vus sur un vrai site) : TalkBack redit le premier titre deux fois de suite ; NVDA met le nom d'un
    # onglet devant un titre (« Pour les écoles, property page, ») ; JAWS dit « F A Qs », les autres « FAQs » ou « FA Qs ».
    # Tous d'accord : aucune différence attendue, et surtout pas « Besoin d’aide ? » + « FAQs » + … collés en morceaux.
    q = 'https://exemple.org/q'
    ecrire(d, 'banc-jaws-resultats-chiffres-1/sortie/03_q/jaws_titres.txt', [
        f'=== jaws : {q} : touche H (titre suivant) ===', '1\tBesoin d’aide ? heading level 1', '2\tF A Qs heading level 2',
        "3\tUn monde plus simple pour tous au quotidien heading level 2"])
    ecrire(d, 'banc-nvda-resultats-chiffres-1/sortie/03_q/nvda_titres.txt', [
        f'=== nvda : {q} : titre suivant ===', '1\tmain landmark, Besoin d’aide ?, heading, level 1',
        '2\tPour les écoles, property page, FA Qs, heading, level 2',
        "3\tUn monde plus simple pour tous au quotidien, heading, level 2", '4\tno next heading'])
    ecrire(d, 'banc-talkback-resultats-chiffres-1/sortie/03_q/talkback.txt', [
        f'=== page 03_q : {q} ===', 'Besoin d’aide ?  heading 1', 'Besoin d’aide ?  heading 1', 'FAQs, heading 2',
        "Un monde plus simple pour tous au quotidien heading 2"])
    # page 4 (vue sur un vrai site) : un titre vide (seulement un caractère invisible, U+200D), puis un titre qui commence
    # par ce caractère. Deux titres à part, pas un titre en deux morceaux.
    r, zwj = 'https://exemple.org/r', '‍'
    ecrire(d, 'banc-jaws-resultats-chiffres-1/sortie/04_r/jaws_titres.txt', [
        f'=== jaws : {r} : touche H (titre suivant) ===', f'1\t{zwj} heading level 2', f'2\t{zwj} Nos autres exemples heading level 2'])
    ecrire(d, 'banc-nvda-resultats-chiffres-1/sortie/04_r/nvda_titres.txt', [
        f'=== nvda : {r} : titre suivant ===', f'1\t{zwj}, heading, level 2', '2\tNos autres exemples, heading, level 2'])
    ecrire(d, 'banc-talkback-resultats-chiffres-1/sortie/04_r/talkback.txt', [
        f'=== page 04_r : {r} ===', f'{zwj}, heading 2', 'Nos autres exemples, heading 2'])
    # page 5 : même chose, mais JAWS n'a pas le titre vide : celui de NVDA reste à part (une différence attendue)
    s5 = 'https://exemple.org/s'
    ecrire(d, 'banc-jaws-resultats-chiffres-1/sortie/05_s/jaws_titres.txt', [
        f'=== jaws : {s5} : touche H (titre suivant) ===', '1\tNos autres exemples heading level 2'])
    ecrire(d, 'banc-nvda-resultats-chiffres-1/sortie/05_s/nvda_titres.txt', [
        f'=== nvda : {s5} : titre suivant ===', f'1\t{zwj}, heading, level 2', '2\tNos autres exemples, heading, level 2'])
    # page 6 : la touche H part du curseur ; la page commence par son titre de niveau 1, que la liste des titres de
    # VoiceOver sur Mac n'a pas, mais que sa lecture a. JAWS lit ligne par ligne un titre en deux morceaux : son premier
    # morceau n'est pas un titre de plus.
    t6 = 'https://exemple.org/t'
    ecrire(d, 'banc-voiceover-resultats-chiffres-1/sortie/06_t/voiceover_titres.txt', [
        f'=== voiceover : {t6} : titre suivant ===', '1\theading level 3 Sous-titre'])
    ecrire(d, 'banc-voiceover-resultats-chiffres-1/sortie/06_t/voiceover_parcours.txt', [
        f'=== voiceover : {t6} : élément suivant, 60 fois au plus ===', '0\theading level 1 Grand titre',
        '1\theading level 3 Sous-titre'])
    ecrire(d, 'banc-jaws-resultats-chiffres-1/sortie/06_t/jaws_titres.txt', [
        f'=== jaws : {t6} : touche H (titre suivant) ===', '1\tGrand titre heading level 1', '2\tSous-titre heading level 3'])
    ecrire(d, 'banc-jaws-resultats-chiffres-1/sortie/06_t/jaws_parcours.txt', [
        f'=== jaws : {t6} : flèche bas (ligne suivante), 200 fois au plus ===', '0\tFrench Grand heading level 1',
        '1\ttitre', '2\tSous-titre heading level 3'])
    # page 2 : la page d'essai, servie autrement par chaque banc ; tous d'accord (aucune différence entre lecteurs),
    # mais la page a ses fautes posées : un saut du niveau 1 au niveau 3, un bouton sans nom, un lien-image sans nom
    n3 = 'Un titre de niveau 3 après le niveau 1'
    ecrire(d, 'banc-jaws-resultats-chiffres-1/sortie/02_fautes/jaws_titres.txt', [
        '=== jaws : http://localhost:8000/fautes.html : touche H (titre suivant) ===', "1\tPage d'essai heading level 1",
        f'2\t{n3} heading level 3'])
    ecrire(d, 'banc-nvda-resultats-chiffres-1/sortie/02_fautes/nvda_titres.txt', [
        '=== nvda : file:///D:/a/bancs/banc-nvda-voiceover-mac/demo/fautes.html : titre suivant ===',
        "1\tPage d'essai, heading, level 1", f'2\t{n3}, heading, level 3'])
    ecrire(d, 'banc-nvda-resultats-chiffres-1/sortie/02_fautes/nvda_parcours.txt', [
        '=== nvda : file:///D:/a/bancs/banc-nvda-voiceover-mac/demo/fautes.html : élément suivant, 60 fois au plus ===',
        "0\theading, level 1, Page d'essai", '1\tbutton', '2\tsame page, link, Unlabeled graphic',
        '3\tsame page, link, home', '4\tEnvoyer le message, button'])
    ecrire(d, 'banc-talkback-resultats-chiffres-1/sortie/02_fautes/talkback.txt', [
        '=== page 02_fautes : http://10.0.2.2:8000/fautes.html ===', "Page d'essai, heading 1", 'button',
        'Double-tap to activate', f'{n3}, heading 3'])
    ecrire(d, f'{ios}/complet/Test_02_1/02_voiceover_ios_complet.txt', [
        '=== voiceover-ios : http://127.0.0.1:8765/fautes.html : élément suivant ===',
        f"1\t{H}\tPage d'essai Niveau d’en-tête 1", f'2\t{H}\tBouton', f'3\t{H}\t{n3} Niveau d’en-tête 3'])


class EssaisCoteACote(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        fabriquer(cls.tmp.name)
        cls.pages = cac.charger(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_cle_rapproche_jaws_et_nvda(self):
        self.assertEqual(cac.cle('MÉTÉO colon Le temps qu\'il fera demain !'),
                         cac.cle('MÉTÉO : Le temps qu\'il fera demain !'))
        self.assertEqual(cac.cle('Inscrivez dash vous'), cac.cle('Inscrivez-vous'))

    def test_pages_regroupees(self):
        self.assertEqual(sorted(self.pages), ["fautes.html (page d'essai)", 'https://exemple.org/p', 'https://exemple.org/q',
                                              'https://exemple.org/r', 'https://exemple.org/s',
                                              'https://exemple.org/t'])
        self.assertEqual(set(self.pages["fautes.html (page d'essai)"]['lecteurs']), {'jaws', 'nvda', 'talkback', 'voiceover-ios'})

    def test_voiceover_ios_essai_retenu_et_version_complete(self):
        textes = [t for t, _ in self.pages['https://exemple.org/p']['lecteurs']['voiceover-ios']['parcours']]
        self.assertNotIn('Leurre pas retenu Niveau d’en-tête 1', textes)
        self.assertNotIn('Leurre brut Niveau d’en-tête 1', textes)
        self.assertIn('Titre B Niveau d’en-tête 2', textes)  # la phrase entière, pas la phrase coupée
        self.assertIn('Conseil sur mesure pour votre équipe Lien', textes)  # phrase sur deux lignes recollée

    def test_talkback_sans_conseils(self):
        textes = [t for t, _ in self.pages['https://exemple.org/p']['lecteurs']['talkback']['parcours']]
        self.assertNotIn('Double-tap to activate', textes)
        self.assertIn('Une image, graphic', textes)

    def test_jaws_s_arrete_au_retour_en_haut(self):
        titres = cac.titres_du_lecteur('jaws', self.pages['https://exemple.org/p']['lecteurs']['jaws'])
        self.assertEqual([t for _, t, _ in titres], ['Titre A', 'Titre B', 'Titre C'])

    def test_differences_posees(self):
        page = self.pages['https://exemple.org/p']
        listes = {l: cac.titres_du_lecteur(l, page['lecteurs'][l]) for l in page['lecteurs']}
        maitre = cac.rapprocher(listes)
        self.assertEqual(len(maitre), 3)
        a, b, c = maitre
        self.assertEqual(len(a['par']['voiceover-ios']), 2)  # « Titre A » en deux arrêts
        self.assertEqual(a['par']['voiceover'][0][2], '2 items')
        self.assertEqual({n for v in b['par'].values() for n, _, _ in v}, {2})
        self.assertEqual(c['par']['jaws'][0][0], 3)
        self.assertEqual(c['par']['nvda'][0][0], 2)
        self.assertNotIn('voiceover', c['par'])
        self.assertNotIn('talkback', c['par'])
        out = []
        self.assertEqual(cac.rapport_titres(page, out), 2)  # A (morceaux) et C (niveau, absents)
        texte = '\n'.join(out)
        self.assertIn('en 2 arrêts', texte)
        self.assertIn('TalkBack : pas dans son relevé', texte)

    def test_page_d_accord_sans_difference(self):
        out = []
        self.assertEqual(cac.rapport_titres(self.pages["fautes.html (page d'essai)"], out), 0)

    def test_fautes_posees_de_la_page_d_essai(self):
        page = self.pages["fautes.html (page d'essai)"]
        out = []
        cac.rapport_titres(page, out)
        self.assertEqual(page['sauts'], 1)  # du niveau 1 au niveau 3
        self.assertIn('Saut de niveau : du niveau 1 au niveau 3.', '\n'.join(out))
        out = []
        cac.rapport_lecteurs(page, out)
        texte = '\n'.join(out)
        self.assertIn('Dits sans nom', texte)
        for attendu in ('« button »', '« same page, link, Unlabeled graphic »', '« Bouton »'):
            self.assertIn(attendu, texte)
        self.assertFalse(cac.sans_nom('Envoyer le message, button'))  # témoin : un bouton bien nommé
        self.assertFalse(cac.sans_nom('same page, link, home'))
        self.assertFalse(cac.sans_nom('collapsed,  menu, menu pop up button'))  # un bouton nommé « menu »

    def test_titre_vide_a_part(self):
        page = self.pages['https://exemple.org/r']
        maitre = cac.rapprocher({l: cac.titres_du_lecteur(l, page['lecteurs'][l]) for l in page['lecteurs']})
        self.assertEqual(len(maitre), 2)
        self.assertTrue(all(len(v) == 1 for e in maitre for v in e['par'].values()))  # aucun « en 2 arrêts »
        self.assertEqual(cac.cite('‍'), '(vide : seulement U+200D)')
        out = []
        self.assertEqual(cac.rapport_titres(page, out), 0, '\n'.join(out))

    def test_titre_vide_jamais_colle_en_morceau(self):
        page = self.pages['https://exemple.org/s']
        maitre = cac.rapprocher({l: cac.titres_du_lecteur(l, page['lecteurs'][l]) for l in page['lecteurs']})
        self.assertEqual(len(maitre), 2)
        self.assertTrue(all(len(v) == 1 for e in maitre for v in e['par'].values()))
        out = []
        self.assertEqual(cac.rapport_titres(page, out), 1, '\n'.join(out))  # le titre vide, que JAWS n'a pas

    def test_premier_titre_hors_de_la_touche_h(self):
        page = self.pages['https://exemple.org/t']
        vo = cac.titres_du_lecteur('voiceover', page['lecteurs']['voiceover'])
        self.assertEqual([(n, t) for n, t, _ in vo], [(1, 'Grand titre'), (3, 'Sous-titre')])
        self.assertIn('pas à la touche H', vo[0][2])
        jaws = cac.titres_du_lecteur('jaws', page['lecteurs']['jaws'])
        self.assertEqual([(n, t) for n, t, _ in jaws], [(1, 'Grand titre'), (3, 'Sous-titre')])  # pas « French Grand »
        out = []
        self.assertEqual(cac.rapport_titres(page, out), 0, '\n'.join(out))
        self.assertEqual(page['sauts'], 1)

    def test_sans_nom_comme_le_disent_les_lecteurs(self):
        # mots relevés sur la page d'essai, exécution 49003027976
        for t in ('Unlabeled 2 Button | French', 'Unlabeled graphic Graphic w AAA Cw AAAQABAAAC Ak QBA Ds equals',
                  'This image isn‘t labeled. Open the More Options menu at the top right to get image descriptions. '
                  'Unlabeled image', 'button', 'Bouton'):
            self.assertTrue(cac.sans_nom(t), t)
        for t in ('Envoyer le message Button | French', 'French home same page link additional content available | To '
                  'activate press Enter.', 'Envoyer le message, button'):
            self.assertFalse(cac.sans_nom(t), t)

    def test_lecture_qui_repart_en_haut(self):
        # TalkBack sur une page courte : la lecture repart en haut et relit les mêmes titres
        lus = [('A, heading 1', ''), ('Un paragraphe', ''), ('B, heading 3', ''), ('Fin', ''), ('A, heading 1', ''),
               ('Un paragraphe', ''), ('B, heading 3', ''), ('A, heading 1', '')]
        self.assertEqual([(n, t) for n, t, _ in cac.titres_du_lecteur('talkback', {'parcours': lus})], [(1, 'A'), (3, 'B')])
        # un vrai titre qui revient plus loin, sans le second : gardé
        lus2 = [('A, heading 1', ''), ('B, heading 2', ''), ('C, heading 2', ''), ('A, heading 2', ''), ('D, heading 2', '')]
        self.assertEqual(len(cac.titres_du_lecteur('talkback', {'parcours': lus2})), 5)

    def test_page_pas_lue_par_l_iphone(self):
        # exécution 49003027976 : VoiceOver sur iPhone n'a lu une page d'essai à aucun de ses 6 essais
        page = self.pages['https://exemple.org/q']
        self.assertNotIn('voiceover-ios', page['lecteurs'])  # les essais refaits, pas retenus, ne sont pas lus
        self.assertEqual(page['pas_lue'], {'voiceover-ios': 'aucun essai retenu sur 2 : la page a été refaite, sans succès'})
        presents = [l for l in cac.ORDRE if any(l in x['lecteurs'] for x in self.pages.values())]
        lignes, manque = cac.lignes_lecture(page, presents)
        texte = '\n'.join(lignes)
        self.assertIn('Pas lue par : VoiceOver sur iPhone (aucun essai retenu sur 2', texte)
        self.assertIn('Pas dans les résultats de : VoiceOver sur Mac.', texte)
        self.assertEqual(manque, 'pas lue par VoiceOver sur iPhone ; pas dans les résultats de VoiceOver sur Mac')
        self.assertEqual(cac.lignes_lecture(self.pages['https://exemple.org/p'], presents)[1], '')  # lue par les cinq

    def test_talkback_s_arrete_au_bout_de_la_page(self):
        # exécution 49003027976 : sur une page courte, TalkBack dit « No next », passe à la barre de Chrome, puis relit
        g = '=== geste 4 ==='
        with tempfile.TemporaryDirectory() as d:
            ecrire(d, 'sortie/07_u/talkback.txt', [
                '=== page 07_u : https://exemple.org/u ===', 'Web View', g, 'Accueil, link', g, 'Une image, graphic', g,
                'Un paragraphe.', g, 'Fin de la page.', g, 'No next Default', g, 'No next Default', g, 'Home, Button', g,
                'exemple.org/u, Edit box', g, 'Accueil, link', g, 'Une image, graphic'])
            lus = cac.lire_lignes(Path(d) / 'sortie/07_u/talkback.txt', 'talkback')
            # « No next » dans les 3 premiers gestes (TalkBack partait du bas de la page) : pas un arrêt
            ecrire(d, 'sortie/08_v/talkback.txt', [
                '=== page 08_v : https://exemple.org/v ===', 'Web View', g, 'No next Default', g, 'Home, Button', g,
                'Accueil, link', g, 'Un paragraphe.', g, 'No next Default', g, 'Home, Button'])
            lus2 = cac.lire_lignes(Path(d) / 'sortie/08_v/talkback.txt', 'talkback')
        self.assertEqual([t for t, _ in lus], ['Web View', 'Accueil, link', 'Une image, graphic', 'Un paragraphe.',
                                               'Fin de la page.'])
        self.assertEqual([t for t, _ in lus2], ['Web View', 'Home, Button', 'Accueil, link', 'Un paragraphe.'])

    def test_cas_d_un_vrai_site_sans_fausse_difference(self):
        page = self.pages['https://exemple.org/q']
        self.assertEqual(len(cac.titres_du_lecteur('talkback', page['lecteurs']['talkback'])), 3)  # titre redit : un seul
        out = []
        self.assertEqual(cac.rapport_titres(page, out), 0, '\n'.join(out))


if __name__ == '__main__':
    unittest.main()
