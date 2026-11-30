#!/usr/bin/env python3
"""参照整合性を検査し、条件付き規則を RDF の記述文として出力する。"""
import argparse
from pathlib import Path

import yaml
from rdflib import Graph, Literal, Namespace, RDF

BASE = Namespace("https://w3id.org/software-design-ontology/aggregate/")
HERE = Path(__file__).resolve().parent


def export(data_path, output):
    schema = yaml.safe_load((HERE / "aggregate.yaml").read_text())
    data = yaml.safe_load(Path(data_path).read_text())
    ids = [concept["id"] for concept in data["concepts"]]
    if len(ids) != len(set(ids)):
        raise ValueError("重複した概念 ID")
    predicates = schema["enums"]["Predicate"]["permissible_values"]
    modalities = schema["enums"]["Modality"]["permissible_values"]
    graph = Graph()
    graph.bind("agg", BASE)
    for concept in data["concepts"]:
        node = BASE["concept/" + concept["id"]]
        graph.add((node, RDF.type, BASE.Concept))
        graph.add((node, BASE.label, Literal(concept["label"], lang="ja")))
        graph.add((node, BASE.definition, Literal(concept["definition"], lang="ja")))
    for name, definition in predicates.items():
        graph.add((BASE["predicate/" + name], BASE.definition, Literal(definition["description"], lang="ja")))
    for i, relation in enumerate(data["relations"], 1):
        if relation["subject"] not in ids or relation["object"] not in ids:
            raise ValueError(f"未登録の概念 ID: relation {i}")
        if relation["predicate"] not in predicates or relation["modality"] not in modalities:
            raise ValueError(f"未知の述語または種別: relation {i}")
        if relation["modality"] == "rule" and not relation.get("condition"):
            raise ValueError(f"規則の条件がありません: relation {i}")
        subject = BASE["concept/" + relation["subject"]]
        predicate = BASE["predicate/" + relation["predicate"]]
        obj = BASE["concept/" + relation["object"]]
        statement = BASE[f"statement/{i:03d}"]
        graph.add((statement, RDF.type, RDF.Statement))
        graph.add((statement, RDF.subject, subject))
        graph.add((statement, RDF.predicate, predicate))
        graph.add((statement, RDF.object, obj))
        graph.add((statement, BASE.modality, Literal(relation["modality"])))
        if relation.get("condition"):
            graph.add((statement, BASE.condition, Literal(relation["condition"], lang="ja")))
        for key, value in relation["source"].items():
            graph.add((statement, BASE["source_" + key], Literal(value)))
        if relation["modality"] == "definition":
            graph.add((subject, predicate, obj))
    graph.serialize(destination=output, format="turtle")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("data")
    parser.add_argument("output")
    args = parser.parse_args()
    export(args.data, args.output)
