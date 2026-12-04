# Catálogo de peças

Prévia local, a partir da pasta `catalogo`.

```sh
python3 -m http.server 4173 --bind 127.0.0.1
```

Abra <http://127.0.0.1:4173/>.

O arquivo `produtos.json` segue a ordem do ranking da execução #181. A quantidade vendida é usada somente na exportação e não é enviada ao navegador. Cada botão de cor seleciona uma URL de imagem cadastrada em uma variante do Estoque. As imagens carregam do endereço original.

Para atualizar as fotos a partir do banco do Estoque, execute no diretório `estoque/backend`.

```sh
./.venv/bin/python manage.py shell -c 'import runpy; runpy.run_path("../../catalogo/exportar.py")'
```

O exportador lê a planilha de ranking da execução #181 na raiz do projeto. A execução usa o banco configurado no Estoque para consultar as variantes e salva o JSON junto da página.
