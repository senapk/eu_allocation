import random

n_pessoas = 1280000
fila: list[int] = list(range(1, n_pessoas + 1))
random.shuffle(fila)

n_falsos = n_pessoas // 2
falsos: set[int] = set(random.sample(fila, n_falsos))
# 2 N^2

verdadeiros: list[int] = []
for elem in fila: # O(N)
    if elem not in falsos: # O(1)
        verdadeiros.append(elem) # O        fila[index] = -1  # marca como removido
