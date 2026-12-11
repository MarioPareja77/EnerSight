# Informe de validació de variables (M3)

| Comprovació | Estat | Detall |
|---|---|---|
| Estructura de la taula | OK | 526320 files; variables base disponibles |
| Claus absents | OK | 0 files afectades |
| Duplicats (edifici, hora) | OK | 0 duplicats |
| Marques temporals | OK | 0 dates absents o no vàlides |
| Continuïtat horària | OK | 0 intervals diferents d'una hora |
| Registres a hora exacta | OK | 0 registres fora d'hora |
| Buits a les variables del model | AVIS | Màxim 0.05 % a precipitacio; inclou no numèrics i infinits |
| Buits a les variables de nivell recent | OK | consum_hora_setmana_4s: màxim 3.80 % absents per edifici després del període inicial, 0 invàlids; consum_mitja_28d: màxim 4.81 % absents per edifici després del període inicial, 0 invàlids |
| Rang de 'temperatura' [-50, 60] | OK | 0 valors fora de rang o no enters |
| Rang de 'humitat' [0, 100] | OK | 0 valors fora de rang o no enters |
| Rang de 'radiacio' [0, 1400] | OK | 0 valors fora de rang o no enters |
| Rang de 'precipitacio' [0, 300] | OK | 0 valors fora de rang o no enters |
| Rang de 'hora' [0, 23] | OK | 0 valors fora de rang o no enters |
| Rang de 'dia_setmana' [0, 6] | OK | 0 valors fora de rang o no enters |
| Rang de 'mes' [1, 12] | OK | 0 valors fora de rang o no enters |
| Rang de 'cap_setmana' [0, 1] | OK | 0 valors fora de rang o no enters |
| Rang de 'festiu' [0, 1] | OK | 0 valors fora de rang o no enters |
| Rang de 'laborable' [0, 1] | OK | 0 valors fora de rang o no enters |
| Consum objectiu | AVIS | 0 invàlids i 10124 absents; cal filtrar objectius absents abans d'entrenar |
| Coherència laborable/festiu | OK | 0 incoherències |
| Calendari respecte de timestamp | OK | 0 incoherències; això no certifica l'alineació entre fonts |
| Codificació cíclica hora | OK | 0 parelles sin/cos invàlides |
| Codificació cíclica dow | OK | 0 parelles sin/cos invàlides |
| Codificació cíclica doy | OK | 0 parelles sin/cos invàlides |
| Suposicions meteorològiques | AVIS | 105264 files amb latitud estimada o precipitació assumida; revisar-ne l'impacte |
