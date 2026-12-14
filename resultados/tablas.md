## Tiempo medio de CPU (5 réplicas) y memoria pico

| N | Algoritmo | Tiempo medio (s) | Desv. (s) | Memoria pico (KiB) | ¿BB exacto? |
|---|---|---|---|---|---|
| 10 | Ramificación y poda | 27,3062 | 0,4865 | 1 601,4 | sí |
| 10 | Heurística geométrica | 0,0028 | 0,0004 | 11,2 |  |
| 10 | Recocido simulado | 0,9000 | 0,0668 | 8,4 |  |
| 15 | Ramificación y poda | 60,0344 | 0,0070 | 1 565,5 | no (límite) |
| 15 | Heurística geométrica | 0,0058 | 0,0005 | 17,9 |  |
| 15 | Recocido simulado | 1,4750 | 0,1022 | 9,6 |  |
| 20 | Ramificación y poda | 60,0312 | 0,0110 | 1 298,9 | no (límite) |
| 20 | Heurística geométrica | 0,0109 | 0,0012 | 26,0 |  |
| 20 | Recocido simulado | 2,2812 | 0,1511 | 14,6 |  |
| 25 | Ramificación y poda | 60,0375 | 0,0086 | 1 782,1 | no (límite) |
| 25 | Heurística geométrica | 0,0197 | 0,0018 | 34,5 |  |
| 25 | Recocido simulado | 3,1562 | 0,0690 | 11,9 |  |

## Calidad de los frentes (media de 5 réplicas)

| N | Algoritmo | Soluciones | HV | Desv. HV | HV / HV ref. | Diversidad | En frente ref. | Mín. distancia | Mín. riesgo | Mín. recargas |
|---|---|---|---|---|---|---|---|---|---|---|
| 10 | Ramificación y poda | 15,0 | 0,659 | 0,000 | 1,000 | 0,518 | 15,0 | 62,6 | 4,61 | 1,0 |
| 10 | Heurística geométrica | 4,0 | 0,486 | 0,000 | 0,737 | 0,715 | 1,0 | 62,6 | 4,92 | 1,0 |
| 10 | Recocido simulado | 11,0 | 0,610 | 0,000 | 0,925 | 0,554 | 6,0 | 62,6 | 4,61 | 1,0 |
| 15 | Ramificación y poda | 15,0 | 0,744 | 0,000 | 0,841 | 0,873 | 5,0 | 80,6 | 7,58 | 2,0 |
| 15 | Heurística geométrica | 4,0 | 0,596 | 0,000 | 0,674 | 0,990 | 2,0 | 80,6 | 7,90 | 2,0 |
| 15 | Recocido simulado | 12,2 | 0,862 | 0,012 | 0,973 | 0,637 | 12,0 | 80,6 | 7,83 | 2,0 |
| 20 | Ramificación y poda | 19,2 | 1,111 | 0,012 | 0,946 | 0,391 | 4,0 | 66,5 | 7,04 | 2,0 |
| 20 | Heurística geométrica | 3,0 | 0,827 | 0,000 | 0,704 | 0,538 | 0,0 | 69,3 | 7,10 | 2,0 |
| 20 | Recocido simulado | 22,6 | 1,078 | 0,050 | 0,917 | 0,396 | 6,8 | 68,9 | 6,98 | 2,0 |
| 25 | Ramificación y poda | 2,0 | 0,474 | 0,000 | 0,385 | 1,165 | 0,0 | 96,4 | 13,45 | 3,0 |
| 25 | Heurística geométrica | 2,0 | 0,474 | 0,000 | 0,385 | 1,165 | 0,0 | 96,4 | 13,45 | 3,0 |
| 25 | Recocido simulado | 18,6 | 1,097 | 0,207 | 0,891 | 0,298 | 5,2 | 95,2 | 11,72 | 2,2 |
