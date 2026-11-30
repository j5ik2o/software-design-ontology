# Evans 本編に基づく集約オントロジー

[集約オントロジーの実データ](ontology/data.yaml) と [LinkML スキーマ](ontology/aggregate.yaml) は、Evans『Domain-Driven Design』第6章の AGGREGATES 節に基づく。13 概念、11 述語、13 関係を収録する。各関係の `source` に節名、コピー済み `references/ddd.txt` の 1 始まりの行範囲、原文の日本語要旨を記載した。本文自体は収録していない。例えば `sed -n '6781,6784p' references/ddd.txt` で該当箇所を確認できる。

`modality: rule` は設計上の規則を表し、`condition` に適用条件や例外を記載する。RDF ではすべての関係を `rdf:Statement` として出典・条件と共に出力し、定義的な関係だけを主語・述語 IRI・目的語の直接の辺としても出力する。規則は無条件の辺にしないため、`rdf:predicate` で述語 IRI を指定して記述文を問い合わせる。述語の意味と方向はスキーマの `Predicate` にある。

以下のコマンドは Python 3.12 と uv を使い、初回は依存取得が必要。外部推論は使わない。

```sh
uv tool run --python 3.12 --from 'ontogpt==1.2.0' --with 'litellm==1.100.0' linkml-validate -s ontology/aggregate.yaml -C Ontology ontology/data.yaml
uv tool run --python 3.12 --from 'ontogpt==1.2.0' --with 'litellm==1.100.0' python -m unittest discover -s ontology -p 'test_*.py' -v
uv tool run --python 3.12 --from 'ontogpt==1.2.0' --with 'litellm==1.100.0' python ontology/export.py ontology/data.yaml aggregate.ttl
```

エクスポートは未知の述語、未登録の概念 ID、重複 ID、条件のない規則を拒否する。LinkML 検証とエクスポート検査を両方実行する。テストは不正な参照の拒否、述語 IRI による SPARQL 問い合わせ、条件付き規則が無条件の辺として出力されないことを確認する。

## OntoGPT 抽出実験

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
