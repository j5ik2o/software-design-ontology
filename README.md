# Evans 本編での OntoGPT 実験

詳細は [実施報告](report.md) を参照。`relations.yaml` は分野固有の関係を指定しない LinkML テンプレート、`expected.yaml` は抽出前に固定した評価基準。本文と生成ログはローカル限定で `references/ddd.txt` と `local-run/` に置く。これらは `.gitignore` で除外する。

再現には Python 3.12、uv、Ollama、`ollama pull qwen2.5:7b` が必要。14B を試す場合は `ollama pull qwen2.5:14b` も必要。初回だけ依存パッケージを取得するため `uv tool run --python 3.12 --from 'ontogpt==1.2.0' --with 'litellm==1.100.0' ontogpt extract --help` を実行する。コピー済み原文から固定断片を作る。

```sh
mkdir -p local-run
python3 -c 'from pathlib import Path; p=Path("references/ddd.txt").read_text(); Path("local-run/sample.txt").write_text("".join(p.splitlines(keepends=True)[1545:1574]))'
env OLLAMA_API_BASE=http://127.0.0.1:11434 OLLAMA_HOST=127.0.0.1:11434 LITELLM_TELEMETRY=False uv tool run --offline --python 3.12 --from 'ontogpt==1.2.0' --with 'litellm==1.100.0' ontogpt extract -t relations.yaml -i local-run/sample.txt -m ollama/qwen2.5:7b --api-base http://127.0.0.1:11434 --no-validate-terms -p 0 -o local-run/sample.yaml >local-run/sample.log 2>&1
uv tool run --offline --python 3.12 --from 'ontogpt==1.2.0' --with 'litellm==1.100.0' linkml-validate relations.yaml
```

抽出結果の `extracted_object` のみを次で保存し、LinkML で検証できる。

```sh
uv tool run --offline --python 3.12 --from 'ontogpt==1.2.0' --with 'litellm==1.100.0' python -c 'import yaml; from pathlib import Path; a=yaml.safe_load(Path("local-run/sample.yaml").read_text()); Path("local-run/extracted.yaml").write_text(yaml.safe_dump(a["extracted_object"],allow_unicode=True))'
uv tool run --offline --python 3.12 --from 'ontogpt==1.2.0' --with 'litellm==1.100.0' linkml-validate -s relations.yaml -C Extraction local-run/extracted.yaml
```

空オブジェクトの合格は内容の正しさを意味しない。


## 回復試験と章分割

初回条件は `relations.yaml` のまま保存している。回復構成は `relations-recovery.yaml`、より強い引用指定の試行は `relations-recovery2.yaml`。上記コマンドの `-t` の値を変更し、次の引数を追加する。

```sh
--system-message '出力は指定キーと値の行だけにしてください。キーは変更せず、各値はキーと同じ行に記載してください。複数の値は半角セミコロンで区切り、箇条書きは禁止します。'
```

別断片の再現は `sample.txt` の行スライスを `[1664:1676]` に変更し、`expected-alt.yaml` を参照する。章分割は `python3 scripts/split_chapters.py` で実行し、`local-run/chunks/manifest.json` の章・元行番号・バイト数・ハッシュで追跡する。詳細な成否と制約は実施報告の回復試験を参照する。
