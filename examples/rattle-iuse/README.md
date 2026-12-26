# Приложение на Rattle + сторонний крейт из экосистемы

Берём `PraxisGrove/rattle-dsu` (union-find, доказанный крейт из индекса сообщества)
и собираем с ним свой бинарь — без Bazel и без пакетного менеджера.

```bash
# крейт (github.com/PraxisGrove/rattle-dsu)
curl -L https://codeload.github.com/PraxisGrove/rattle-dsu/tar.gz/refs/heads/main | tar xz
R=../../third_party/rattle/rattle
LIBS=""; for c in core os access heap global alloc std; do LIBS="$LIBS $c=$R/lib/$c.rti"; done
$R/bin/rattle build --unproved --crate-name dsuapp --output dsuapp \
  --library-crates core,os,access,heap,global,alloc,std $LIBS \
  dsu=rattle-dsu-main/src/lib.rt,core,std \
  dsuapp=main.rt,core,std,dsu
./dsuapp
```

Вывод (проверено):

```
вершин: 6
компонент: 2
find(4) = 2 , find(0) = 2
0 и 3 связаны: true
0 и 5 связаны: false
```
