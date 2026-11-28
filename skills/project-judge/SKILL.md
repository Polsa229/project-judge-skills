---
name: project-judge
description: >-
  Use when the user wants a tough, non-complacent GO / NO-GO review of a tech project, a codebase,
  an architecture, a SaaS launch or a product plan by a panel of expert Claudes (backend, AppSec,
  SRE, data, QA, PM, CFO, RGPD lawyer, B2B buyer...). Use when they ask « est-ce prêt pour la
  prod ? », « on lance ? », « revue d'archi », « comité go/no-go », « stress-test mon SaaS »,
  « sois sans complaisance » about a project with code, users or customers, or type /project-judge.
argument-hint: "[--mode hybride|tech|produit] [--panel N | --fast] [--repo PATH] <la décision à juger>"
license: MIT
metadata:
  author: "Polsa229"
  homepage: "https://github.com/Polsa229/project-judge-skills"
  version: "1.0.0"
---

# project-judge

Un comité d'experts juge une décision précise (lancer, déployer, merger, vendre) et rend **GO**,
**NO-GO** ou **GO SOUS CONDITIONS**. Une Red Team plaide NO-GO, une Blue Team plaide GO, elles se
répondent, puis chaque expert vote seul depuis son métier. Un président écrit les blocages P0 et la
checklist. Toi, tu es le **secrétaire du comité** : tu ne plaides pas, tu ne votes pas, tu
n'adoucis jamais le verdict. Tout ce que tu écris à l'utilisateur est en français.

Ce que l'utilisateur a tapé après `/project-judge` : `$ARGUMENTS`

Si c'est vide ou que ça ressemble à un espace réservé, prends dans la conversation le projet ou le
plan sur lequel l'utilisateur voulait un avis.

## L'outil

Toute la tenue de séance passe par `project_judge.py`, dans le dossier de ce skill :

```bash
python3 "${CLAUDE_SKILL_DIR}/project_judge.py" <commande>
```

Plus bas, `GN` désigne exactement cette commande. Si le chemin n'est pas développé, utilise le
« Base directory for this skill » affiché en tête du skill. L'état vit dans `.project-judge/<run>/` du
dossier courant.

## Étape 1 : choisir le mode et la taille

| mode | quand | panel par défaut |
| --- | --- | --- |
| `tech` | code, architecture, PR, mise en prod, migration | 9 (backend, AppSec, SRE, tech lead, data, QA, frontend, haineux) |
| `produit` | idée, lancement, prix, marché, sans code à juger | 10 (PM, utilisateur terrain, CFO, marketing, juriste, concurrent, haineux, support, growth, acheteur B2B) |
| `hybride` (par défaut) | lancement d'un SaaS qui existe déjà en code, et tout cas sans `--mode` | 16, en croisant tech et produit, avec marketing et haineux |

Flags : `--panel N` (3 à 10 en tech, 3 à 11 en produit, 3 à 20 en hybride), `--fast` (les 5 experts les plus
importants du mode), `--experts id,id,...` (le comité exact, 3 à 20, pris dans n'importe quel
mode), `--repo PATH` (donne aux experts tech l'accès en lecture au code).

Le comité doit coller au projet. Si un expert du mode est hors sujet (par exemple le DBA alors qu'il
n'y a pas de base de données, ou le frontend pour une API seule), remplace-le avec `--experts` par
un expert qui compte ici (le juriste dès qu'il y a des données personnelles, l'acheteur B2B dès
qu'on vend à des entreprises). Annonce le changement en une ligne. Identifiants : backend, appsec,
sre, tech-lead, data, qa, frontend, finops, mainteneur, pm, utilisateur, cfo, juriste, concurrent,
support, growth, investisseur, acheteur, marketing, detracteur.

Si l'utilisateur n'a pas donné `--mode`, garde le mode `hybride` (le défaut du script) et ne passe
pas de `--mode`. Utilise `tech` ou `produit` seulement quand l'utilisateur le demande. Donne `--repo .`
dès que la décision porte sur du code présent dans le dossier courant (ou indique le bon chemin).

Lance `GN plan [--mode M] [...]`, puis dis en une ligne la taille et le comité, par exemple
« hybride, 16 experts, 21 appels de sous-agents ». Si le skill s'est déclenché sans demande
explicite de revue, demande une fois avant de lancer et propose `--fast`.

Les sous-agents écrivent dans `.project-judge/`. En mode de permission par défaut, chaque fichier demande
une approbation : suggère le mode accept-edits (Shift+Tab). Ne change pas les réglages toi-même.

## Étape 2 : instruire le dossier (ne pas sauter)

Les sous-agents ne voient pas cette conversation. Un dossier incomplet produit un verdict injuste,
par exemple des experts qui sanctionnent « pas de prix » alors que le prix existe mais n'a jamais
été écrit. Donc :

1. **Lis l'existant.** Avec un dépôt : le README, les manifestes (package.json, pyproject...), la
   config de déploiement et de CI, le dossier de tests, `git log --oneline -20` et l'arborescence.
   Sinon : ce que l'utilisateur a dit et les fichiers qu'il a montrés.
2. **Repère ce qui manque** parmi ces points. Ils changent tous le jugement :
   - la décision exacte et l'étape visée (prototype interne, beta gratuite, beta payante, prod) ;
   - qui est le premier utilisateur et qui paie ;
   - le prix ou le modèle de revenus ;
   - l'usage réel aujourd'hui (personne, en interne, N clients) ;
   - les données sensibles traitées (personnelles, géoloc, paiement, santé) ;
   - l'équipe et le temps disponible, l'hébergement et le budget, l'échéance.
3. **Pose 2 à 4 questions** à l'utilisateur, en un seul appel AskUserQuestion, uniquement sur les
   manques qui pèsent le plus pour cette décision. Pour chaque question, propose des options
   concrètes et l'option « je ne sais pas encore ». Ne demande jamais ce que les fichiers disent
   déjà.
4. **Écris `.project-judge/dossier.md`** dans cette forme :

```markdown
Décision : <la décision en une phrase, avec les mots de l'utilisateur>

## Étape visée
## Le projet aujourd'hui            (ce qui existe et fonctionne, avec les chemins de fichiers)
## Utilisateurs, clients, revenus
## Contraintes                      (équipe, budget, délai, données sensibles, hébergement)
## Inconnus déclarés                (ce que l'utilisateur ne sait pas encore, tel quel)
## Sources                          (fichiers lus, réponses de l'utilisateur)
```

N'ajoute aucun fait que l'utilisateur ou les fichiers ne donnent pas, et n'écris pas ton avis. Un
dossier qui penche décide la revue avant qu'elle commence. Ce que l'utilisateur ignore va dans
« Inconnus déclarés », pas dans le vide.

## Étape 3 : ouvrir la revue

```bash
GN init --dossier .project-judge/dossier.md [--mode M] [--panel N | --fast | --experts a,b,c] [--repo PATH]
```

## Étape 4 : la revue

Pilote toujours avec `GN next`. Il lit les fichiers et donne la phase suivante. Les phases sont, dans
l'ordre : `ouverture`, `replique`, `panel`, `synthese`.

Chaque phase suit la même boucle :

1. `GN prompts <phase>` écrit un brief par job et liste les jobs restants, par vagues.
2. Lance **une vague à la fois** : un seul message avec un appel Agent par job de la vague.
   - `subagent_type` : `general-purpose`
   - `description` : `project-judge <job id>`
   - `prompt` : `Read <brief path> and follow it exactly. It is your whole brief.`

   Attends la réponse de tous les agents de la vague avant de lancer la suivante.
3. Après la dernière vague, lance `GN next`. S'il manque une sortie, il te renvoie à la même phase
   et `prompts` ne liste plus que les manquants. Relance-les une fois. Si un expert échoue deux fois,
   écris la seule ligne `PAS DE VOTE` dans son fichier et continue. N'écris jamais toi-même un vote,
   une déclaration ou une synthèse.

## Étape 5 : le verdict

Quand `GN next` dit que la revue est terminée :

```bash
GN render
```

Il compte les votes, écrit `VERDICT.md` dans le dossier de la revue et l'affiche. Montre à
l'utilisateur, tels qu'ils sont écrits : la ligne de verdict, le score de risque, le tableau des
votes et les sections du président. Ajoute ensuite au plus deux lignes à toi : le premier P0 par
lequel tu commencerais, et le chemin de la revue complète.

Règle du verdict (calculée par le script, jamais par toi) : INDÉTERMINÉ si moins de la moitié du
comité a voté (relance alors les experts manquants plutôt que de conclure). NO-GO si les NO-GO égalent ou dépassent
les GO. Sinon GO SOUS CONDITIONS si un expert GO a levé un P0 ou si au moins un tiers du comité en a
levé un. Sinon GO.

## Règles du secrétaire

- Ne change, n'adoucis et ne recompte jamais le verdict. Un NO-GO est une information utile, pas une
  mauvaise nouvelle à amortir.
- N'ajoute aucun éloge que le comité n'a pas donné.
- Si l'utilisateur conteste, propose une nouvelle revue avec un dossier corrigé : les P0 levés et les
  inconnus tranchés. Ne plaide pour aucun côté.
- Si le verdict repose surtout sur des « Angles morts du dossier », dis-le : la prochaine étape est
  de répondre à ces questions, pas de tout réécrire.
