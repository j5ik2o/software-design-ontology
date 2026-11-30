import copy
import tempfile
import unittest
from pathlib import Path

import yaml
from rdflib import Graph, Namespace, RDF

from export import export

HERE = Path(__file__).resolve().parent
BASE = Namespace("https://w3id.org/software-design-ontology/aggregate/")


class ExportTest(unittest.TestCase):
    def setUp(self):
        self.data = yaml.safe_load((HERE / "data.yaml").read_text())
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.input = Path(self.temp.name) / "input.yaml"
        self.output = Path(self.temp.name) / "output.ttl"

    def run_export(self):
        self.input.write_text(yaml.safe_dump(self.data, allow_unicode=True))
        export(self.input, self.output)

    def test_rejects_unknown_ids_and_predicates(self):
        original = copy.deepcopy(self.data)
        for field, value in (("subject", "unknown"), ("object", "unknown"), ("predicate", "unknown")):
            self.data = copy.deepcopy(original)
            self.data["relations"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.run_export()

    def test_rdf_predicate_query_and_conditional_rule(self):
        self.run_export()
        graph = Graph().parse(self.output)
        query = "SELECT ?o WHERE { <https://w3id.org/software-design-ontology/aggregate/concept/aggregate> <https://w3id.org/software-design-ontology/aggregate/predicate/has_root> ?o }"
        self.assertEqual([row.o for row in graph.query(query)], [BASE["concept/root"]])
        statement = BASE["statement/009"]
        self.assertIn((statement, RDF.predicate, BASE["predicate/references"]), graph)
        rule_query = "SELECT ?s WHERE { ?s <http://www.w3.org/1999/02/22-rdf-syntax-ns#predicate> <https://w3id.org/software-design-ontology/aggregate/predicate/references> }"
        self.assertIn(statement, [row.s for row in graph.query(rule_query)])
        self.assertTrue(list(graph.objects(statement, BASE.condition)))
        self.assertNotIn((BASE["concept/external_object"], BASE["predicate/references"], BASE["concept/root"]), graph)


if __name__ == "__main__":
    unittest.main()
