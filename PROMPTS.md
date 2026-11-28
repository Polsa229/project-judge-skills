# Revues prêtes à l'emploi

Colle l'une de ces commandes dans Claude Code après avoir installé le skill, et remplace les
crochets. Plus tu donnes de détails (chiffres, utilisateurs, étape visée, ce que tu as déjà
essayé), plus le verdict est juste. Avant de lancer le comité, Claude te posera quelques questions
sur ce qui manque.

1. **Lancer un SaaS :** `/project-judge --repo . lancer [le produit] en beta payante auprès de [clients] à [prix] par mois.`
2. **Mettre en production :** `/project-judge --mode tech --repo . déployer [la version] en production pour [nombre] utilisateurs.`
3. **Merger une grosse PR :** `/project-judge --mode tech --repo . merger [la branche] qui [ce qu'elle change].`
4. **Changer d'architecture :** `/project-judge --mode tech --repo . remplacer [l'existant] par [la nouvelle approche], parce que [raisons].`
5. **Une idée sans code :** `/project-judge --mode produit lancer [le produit] pour [cible], vendu [prix], avec [budget / temps].`
6. **Vendre à une entreprise :** `/project-judge --repo . signer [le client] sur [l'offre], avec [exigences connues : SSO, SLA, hébergement…].`
7. **Un deuxième avis sur la réponse de Claude :** `/project-judge le plan que tu viens de me proposer est le bon.` (juste après une proposition de Claude)

Pour économiser ton quota, ajoute `--fast` (5 experts). Pour choisir le comité à la main, utilise
`--experts`, par exemple `--experts backend,appsec,juriste,marketing,detracteur`.
