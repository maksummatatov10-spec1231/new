# Демо: доказатель AnTT ловит ложное доказательство

Проверено на собранном в CI статическом бинаре `antt` (см. `docs/rattle/STATUS.md`).

```bash
# 1. взять AnTT
./scripts/fetch-rattle-via-codeload.sh
ANTT=$(find third_party/rattle -name antt -type f | head -1)
LIB=$(dirname "$(dirname "$ANTT")")/share/lib

# 2. скопировать библиотеку std и добавить туда модуль
rm -rf /tmp/antt-demo && mkdir -p /tmp/antt-demo
cp -r "$LIB" /tmp/antt-demo/lib
cp Bad.antt /tmp/antt-demo/lib/src/Bad.antt
echo 'mod Bad' >> /tmp/antt-demo/lib/src/Lib.antt   # без этого AnTT: NoModule

# 3. проверить
cd /tmp/antt-demo
ANTT_CACHE_DIR=/tmp/antt-cache TERM=dumb "$ANTT" check lib/src/Bad.antt
```

Ожидаемый результат (и он же — правильное поведение):

```
lib/src/Bad.antt:6:7: TypeMismatch: expected type `◌≡◌ {A = ℕ} 0 1`, but this has type `◌≡◌ {A = ℕ} 0 0` (in `bad`)
lib/src/Bad.antt: 0 declaration(s) admitted, 1 rejected, 0 with holes
```

Теперь замените утверждение на верное — `bad : zero ≡ zero` — и AnTT его примет
(`1 declaration(s) admitted, 0 rejected`).
