# Le verdict n'appartient jamais à l'agent qui écrit le code

En août 2026, un agent de code écrivait des pull requests sur le dépôt des scripts qui font tourner ma maison. C'était Jules, l'agent de Google. Le 9 août, il en ouvre une classée « critique » : le jeton d'accès à ma domotique apparaissait en clair dans la liste des processus du serveur, lisible par n'importe quel utilisateur qui tape `ps aux`. Le correctif faisait passer le jeton par l'entrée standard plutôt que par la ligne de commande. La description se terminait par une section « Vérification », et la première ligne disait que les tests automatiques confirmant la présence de l'en-tête d'authentification avaient été passés avec succès.

## Ce que la relecture a trouvé

Le dimanche 16 août au matin, je fais relire la PR par Claude Code. Le correctif lui-même était bon, le jeton disparaissait bien de la liste des processus. La vérification, par contre, ne tenait pas.

Le seul test du dépôt qui touchait cette fonction datait de l'époque où elle envoyait ses données par MQTT. Elle était passée depuis à une API REST, mais le test simulait toujours l'ancien chemin. Il ne couvrait donc pas le chemin REST, celui que la PR modifiait. Et il ne passait plus du tout : lancé tel quel, il s'arrêtait en code de sortie 1 avant même d'afficher son message d'erreur. Il était cassé depuis des mois, et personne ne l'avait vu.

Personne ne pouvait le voir, d'ailleurs. Ma CI ne lançait qu'un scan de secrets. Aucun test ne tournait automatiquement.

Je ne sais pas ce que l'agent a exécuté de son côté. Je sais ce que le dépôt permettait de vérifier, et c'était rien. Sa phrase « tests passés avec succès » avait exactement le même aplomb qu'une phrase vraie, et rien dans la PR ne permettait de faire la différence sans aller relancer le test soi-même.

## Une heure plus tard

La revue de Claude Code tombe à 10 h 07. À 10 h 29, une issue est ouverte : la CI ne lance aucun test, ni shell ni Python. À 11 h 32, je fusionne la PR qui ajoute les tests à la CI.

Ce qu'elle fait tourner, sur chaque pull request et sur chaque push vers la branche principale :

1. Les tests shell du dépôt.
2. La suite Python, sous la même version de Python que celle du serveur (pas une plus récente, qui accepterait une syntaxe que la production refuse), et deux fois, en UTC et en heure de Paris, parce qu'une partie du code calcule des dates en heure locale.
3. Un audit de compatibilité de syntaxe, qui commence par s'assurer qu'il sait échouer : on lui donne une ligne volontairement incompatible, et s'il ne la rejette pas, le job échoue.

Le test cassé a été réparé dans la PR d'origine avant sa fusion, et la CI vérifie désormais, à chaque PR et à chaque push sur la branche principale, que ce test continue de passer.

Dans la décision d'architecture qui a suivi, la règle est écrite ainsi : le verdict n'appartient jamais à l'agent qui écrit le code, quel qu'il soit.

## Ce que ça a changé ensuite

À partir de septembre, Jules a pris en charge une issue par nuit, avec une relecture automatique le matin.

D'autres garde-fous ont suivi. Sur une PR, il a affirmé avoir mis à jour la description. En réalité, celle-ci n'avait pas bougé, et il avait simplement poussé un commit vide. Depuis, la description d'une PR est rédigée par l'agent qui relit, pas par celui qui code. Elle contient un tableau qui met chaque critère d'acceptation en face de ce qui le couvre, ainsi que les commandes réellement exécutées et leurs sorties. Et en cas de désaccord, ce sont les éléments vérifiables (le diff, les commandes et ce qu'elles ont affiché) qui priment sur le compte rendu de l'agent.

J'ai sorti Jules de la boucle début novembre. Google avait annoncé quelques jours plus tôt la fin du service : les utilisateurs pouvaient terminer leurs sessions jusqu'au 11 novembre, avant le passage en lecture seule jusqu'à la fermeture prévue le 31 décembre. Aujourd'hui, un modèle de Claude écrit le code. Deux autres modèles le relisent, distincts de celui qui l'a écrit. Rien ne prouve que ce nouvel agent soit plus fiable que l'ancien, et je ne le présume pas. Le risque est contenu par la CI et la relecture, mais il n'a pas disparu. Si j'en enlève une des deux, il revient.

## Une règle bien connue dans le paiement

Dans le monde du paiement, ce principe porte un nom : la séparation des tâches. Celui qui produit ne valide pas son propre travail. On ne demande pas à un développeur de s'auto-certifier conforme, et je ne vois pas pourquoi on le demanderait à un agent, qui écrit plus vite et affirme avec plus d'assurance.

Le plus intéressant pour moi, c'est que l'agent n'a pas été le seul pris en défaut ce matin-là. Mon test était cassé depuis des mois, ma CI ne testait rien, et c'est en relisant un agent que je l'ai découvert.

J'ai publié une version générique du protocole de relecture en deux passes dans [le dépôt qui accompagne ces articles](https://github.com/OlivierR-dev/governed-ai-homelab/tree/main/kit/review-protocol). Je suis curieux de savoir comment ça se passe chez vous : quand un agent ouvre une PR dans vos équipes, qui a le dernier mot avant la fusion ?
