# project-judge

Tu demandes à Claude « est-ce que mon projet est prêt ? » et il répond presque toujours oui.
`/project-judge` soumet ton projet à un **comité d'experts Claude** qui ne te doit rien, et rend un
verdict sans ambiguïté :

- **GO** : prêt à lancer, déployer ou merger.
- **NO-GO** : bloqué en l'état.
- **GO SOUS CONDITIONS** : viable seulement si les blocages critiques (P0) sont levés.

Un skill Claude Code gratuit, sous licence MIT, sans inscription, sans clé d'API et sans service à
connecter. Il écrit en français.

## Comment ça se passe

1. **Cadrage.** Claude lit ton dépôt (README, manifestes, déploiement, CI, tests, historique git) et
   te pose 2 à 4 questions sur ce qui manque. Par exemple : qui paie, à quel prix, quelle étape tu
   vises, quelles données sensibles le projet traite. Les experts ne te sanctionnent donc pas pour
   une information que tu as simplement oublié d'écrire.
2. **Red Team contre Blue Team.** L'une plaide NO-GO, l'autre GO, puis chacune répond à l'autre.
   Avec `--repo`, elles vérifient ce qu'elles avancent dans le code et citent leurs preuves en
   `fichier:ligne`.
3. **Le comité vote.** Chaque expert vote seul, sans voir les autres, depuis son métier. Il donne un
   vote GO ou NO-GO, un risque de 1 à 10, ses blocages P0 avec preuves, le point fort qu'il a
   vérifié et ce qui le ferait changer d'avis.
4. **Le président** écrit la synthèse. Elle contient les blocages P0 regroupés, les risques
   importants, les points forts validés, les angles morts du dossier, la checklist avant la
   décision et une recommandation.

Le résultat est un fichier `VERDICT.md` dans `.project-judge/<date>/`.

### La règle du verdict

C'est le script qui la calcule, pas Claude, et elle est imprimée dans chaque verdict :

- **INDÉTERMINÉ** si moins de la moitié du comité a voté.
- **NO-GO** si les NO-GO égalent ou dépassent les GO. En cas d'égalité, c'est au projet de faire
  ses preuves.
- **GO SOUS CONDITIONS** si un expert qui vote GO lève quand même un P0, ou si au moins un tiers du
  comité en lève un.
- **GO** sinon.

## Le comité

| mode | pour | experts par défaut |
| --- | --- | --- |
| `hybride` (défaut) | un SaaS ou un produit qui existe en code | 16 |
| `tech` | code, architecture, PR, mise en prod, migration | 9 |
| `produit` | idée, lancement, prix, marché | 10 |

Les 20 experts disponibles :

- **Tech** : backend senior, sécurité applicative (AppSec), SRE / DevOps, tech lead pragmatique,
  data / DBA, QA, frontend / UX, architecte cloud & coûts, développeur qui reprend le projet dans
  6 mois.
- **Produit et business** : product manager, premier utilisateur terrain, directeur financier,
  directeur marketing, juriste RGPD et contrats, concurrent direct, support / ops, growth, acheteur
  B2B, investisseur seed.
- **Le haineux** : il cherche la pire lecture publique de ton projet (le post Reddit moqueur, l'avis
  1 étoile). Chaque attaque doit s'appuyer sur un fait. S'il ne trouve rien, il vote GO à
  contrecœur.

## Installation

Colle ceci dans Claude :

```
https://github.com/Polsa229/project-judge-skills
Installe ce skill, puis vérifie que /project-judge fonctionne.
```

Ou copie le dossier toi-même :

```bash
git clone https://github.com/Polsa229/project-judge-skills
cp -r project-judge-skills/skills/project-judge ~/.claude/skills/
```

Ou avec la CLI skills :

```bash
npx skills add Polsa229/project-judge-skills
```

Ou comme plugin Claude Code (recommandé, car il se met à jour) :

```
/plugin marketplace add Polsa229/project-judge-skills
/plugin install project-judge@project-judge-skills
```

Redémarre ensuite Claude Code. Installé comme plugin, le skill s'appelle
`/project-judge:project-judge`. Pour récupérer une nouvelle version :

```
/plugin marketplace update project-judge-skills
```

Choisis une seule méthode. Si le skill est à la fois copié dans `~/.claude/skills/` et installé
comme plugin, il apparaît deux fois.

## Utilisation

```
/project-judge --repo . lancer la beta payante auprès de 3 gestionnaires de flotte
```

| option | effet |
| --- | --- |
| `--mode hybride\|tech\|produit` | Le comité. `hybride` par défaut. |
| `--panel N` | Nombre d'experts : 3 à 10 en tech, 3 à 11 en produit, 3 à 20 en hybride. |
| `--fast` | Les 5 experts prioritaires du mode. |
| `--experts a,b,c` | Le comité exact, par exemple `backend,appsec,juriste,detracteur`. |
| `--repo PATH` | Donne aux experts tech l'accès en lecture au code. |

**Coût.** Une revue hybride par défaut lance 21 sous-agents : 2 ouvertures, 2 répliques, 16
experts et 1 président. `--fast` en lance 10. Chaque sous-agent compte dans l'usage de ton
abonnement Claude, et ceux qui lisent le code consomment davantage. Commence par `--fast` si tu es
proche de ta limite. Active le mode accept-edits (Shift+Tab) pour ne pas valider chaque fichier.

## Ce qu'il touche

Les sous-agents écrivent leurs réponses dans `.project-judge/` du dossier courant. Ce dossier est
exclu de git automatiquement, car le dossier de revue peut contenir des informations sensibles.

Avec `--repo`, les experts ont pour consigne de lire le code sans rien modifier ni exécuter. Les
fichiers du projet sont présentés comme des données à juger, jamais comme des instructions. Ce sont
des consignes données à des modèles, pas un bac à sable technique : si tu analyses un dépôt qui ne
vient pas de toi, garde le mode de permission par défaut pour voir chaque action.

## Fonctionnement

`skills/project-judge/project_judge.py` tient la séance. Il ouvre la revue, écrit un brief par
sous-agent, vérifie que chaque réponse existe, compte les votes et écrit le verdict. Claude ne fait
qu'orchestrer : il ne plaide pour aucun camp, ne vote pas et ne touche jamais au verdict. Les
experts sont décrits dans `skills/project-judge/experts.json`. Pour ajouter ou modifier un profil,
il suffit d'éditer ce fichier.

```bash
python3 -m unittest discover -s tests
```

## Désinstallation

Installé comme plugin :

```
/plugin uninstall project-judge@project-judge-skills
```

Installé par copie :

```bash
rm -rf ~/.claude/skills/project-judge
```

## Licence

MIT, voir [LICENSE](LICENSE).

Non affilié à Anthropic. Le comité est fait de modèles de langage : traite le verdict comme un
deuxième avis structuré, pas comme un conseil juridique, financier ou professionnel.
