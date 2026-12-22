import unittest

from src.bias_cases import CASE_ORDER, CASES
from src.web import create_app


def _defaults(case_id, **overrides):
    values = dict(CASES[case_id]["defaults"])
    values.update(overrides)
    return values


def _post_defaults(client, case_id, **overrides):
    values = {key: str(value) for key, value in _defaults(case_id, **overrides).items()}
    values["case"] = case_id
    return client.post("/analyze", data=values)


class PageStructureTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config.update(TESTING=True)
        self.client = self.app.test_client()

    def test_root_returns_200_with_case_selector_and_analyze_form(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("<select", body)
        self.assertIn('name="case"', body)
        select_markup = body.split("<select", 1)[1].split("</select>", 1)[0]
        for case_id in CASE_ORDER:
            self.assertIn('value="{}"'.format(case_id), select_markup)
            self.assertIn(case_id, select_markup)
        self.assertIn('action="/analyze"', body)
        self.assertIn('method="post"', body)
        self.assertIn("VDD", body)
        self.assertIn("kΩ", body)
        self.assertIn("mA", body)
        self.assertIn("mA/V²", body)

    def test_case_selector_options_include_family_and_bias_labels(self):
        body = self.client.get("/").get_data(as_text=True)
        for case_id in CASE_ORDER:
            meta = CASES[case_id]
            self.assertIn(meta["family_label"], body)
            self.assertIn(meta["bias_label"], body)

    def test_index_has_graphs_and_schematic_for_default_case(self):
        body = self.client.get("/").get_data(as_text=True)
        self.assertIn('data-role="transfer-bias-chart"', body)
        self.assertIn('data-role="load-line-chart"', body)
        self.assertIn('data-role="schematic"', body)

    def test_index_explains_usage_coverage_and_model_limits(self):
        body = self.client.get("/").get_data(as_text=True)
        for case_id in CASE_ORDER:
            self.assertIn(case_id, body)
        self.assertIn("Model limits", body)
        self.assertIn("Shockley", body)
        self.assertIn("Square-law", body)


class DefaultCasesTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config.update(TESTING=True)
        self.client = self.app.test_client()

    def test_get_each_case_returns_200_model_valid_and_expected_numbers(self):
        expected = {
            "EE01": ("2.000", "-2.000", "11.000"),
            "EE02": ("2.000", "-2.000", "9.000"),
            "EE03": ("4.127", "-1.127", "6.746"),
            "EE04": ("12.500", "1.000", "8.750"),
            "EE05": ("2.000", "-2.000", "9.000"),
            "EE06": ("11.266", "0.747", "7.114"),
            "EE07": ("4.000", "4.000", "7.000"),
            "EE08": ("2.000", "4.000", "10.000"),
            "EE09": ("4.000", "4.000", "4.000"),
        }
        for case_id, numbers in expected.items():
            with self.subTest(case_id=case_id):
                response = self.client.get("/?case={}".format(case_id))
                self.assertEqual(response.status_code, 200)
                body = response.get_data(as_text=True)
                self.assertIn("MODEL_VALID", body)
                self.assertNotIn("Success", body)
                for number in numbers:
                    self.assertIn(number, body)
                self.assertIn(CASES[case_id]["family_label"], body)
                self.assertIn(CASES[case_id]["bias_label"], body)

    def test_post_each_case_defaults_returns_200_and_model_valid(self):
        for case_id in CASE_ORDER:
            with self.subTest(case_id=case_id):
                response = _post_defaults(self.client, case_id)
                self.assertEqual(response.status_code, 200)
                body = response.get_data(as_text=True)
                self.assertIn("MODEL_VALID", body)
                self.assertIn("IDQ", body)
                self.assertIn("VGSQ", body)
                self.assertIn("VDSQ", body)
                self.assertIn("VG", body)
                self.assertIn("VS", body)
                self.assertIn("VD", body)

    def test_post_ee02_default_shows_q_cards_steps_and_graphs(self):
        response = _post_defaults(self.client, "EE02")
        body = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("2.000", body)
        self.assertIn("-2.000", body)
        self.assertIn("9.000", body)
        self.assertIn("Shockley", body)
        self.assertIn("VGS=-ID*RS", body)
        self.assertIn('data-role="transfer-bias-chart"', body)
        self.assertIn('data-role="load-line-chart"', body)
        self.assertIn('data-role="qpoint"', body)
        self.assertIn("IG≈0", body)

    def test_post_ee09_includes_rg_ideal_dc_note(self):
        body = _post_defaults(self.client, "EE09").get_data(as_text=True)
        self.assertIn("RG", body)
        self.assertIn("IG≈0", body)
        self.assertIn("MODEL_VALID", body)

    def test_post_ee08_and_ee09_show_values(self):
        self.assertIn("2.000", _post_defaults(self.client, "EE08").get_data(as_text=True))
        self.assertIn(
            "10.000", _post_defaults(self.client, "EE08").get_data(as_text=True)
        )
        body9 = _post_defaults(self.client, "EE09").get_data(as_text=True)
        self.assertIn("4.000", body9)


class SensitivityAndLimitsTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config.update(TESTING=True)
        self.client = self.app.test_client()

    def test_rs_change_updates_qpoint_on_page(self):
        base = _post_defaults(self.client, "EE02", rs=1.0).get_data(as_text=True)
        changed = _post_defaults(self.client, "EE02", rs=1.5)
        self.assertEqual(changed.status_code, 200)
        changed_body = changed.get_data(as_text=True)
        self.assertIn("2.000", base)
        self.assertNotIn("1.509", base)
        self.assertIn("1.509", changed_body)
        self.assertNotEqual(base, changed_body)

    def test_ee07_below_threshold_is_cutoff_warning_without_model_valid(self):
        response = _post_defaults(self.client, "EE07", vg=1.0)
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("CUTOFF", body)
        self.assertIn("WARNING", body)
        self.assertNotIn("MODEL_VALID", body)
        self.assertIn("data-role=\"cutoff-point\"", body)
        self.assertNotIn("data-role=\"qpoint\"", body)

    def test_ee02_low_vdd_is_triode_warning_without_model_valid(self):
        response = _post_defaults(self.client, "EE02", vdd=6.0)
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("TRIODE", body)
        self.assertIn("WARNING", body)
        self.assertNotIn("MODEL_VALID", body)


class ErrorHandlingTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config.update(TESTING=True)
        self.client = self.app.test_client()

    def assert_clean_400(self, response):
        self.assertEqual(response.status_code, 400)
        body = response.get_data(as_text=True)
        self.assertIn("error", body.lower())
        self.assertNotIn("<svg", body)
        self.assertNotIn("MODEL_VALID", body)
        self.assertNotIn("Success", body)
        self.assertNotIn("IDQ", body)
        return body

    def test_invalid_input_combinations_return_400_error_page(self):
        checks = [
            ("EE02", {"vp": 4.0}),
            ("EE02", {"rs": 0.0}),
            ("EE02", {"vdd": "abc"}),
            ("EE02", {"vdd": ""}),
            ("EE07", {"k": 0.0}),
            ("EE08", {"r1": 0.0}),
            ("EE09", {"rg": 0.0}),
            ("EE01", {"vg": 1.0}),
            ("EE02", {"rd": 1e308}),
            ("EE02", {"idss": None}),
        ]
        for case_id, overrides in checks:
            with self.subTest(case_id=case_id, overrides=overrides):
                values = {
                    key: str(value)
                    for key, value in _defaults(case_id, **overrides).items()
                    if value is not None
                }
                values["case"] = case_id
                if overrides.get("idss", "not-set") is None:
                    values.pop("idss", None)
                response = self.client.post("/analyze", data=values)
                body = self.assert_clean_400(response)
                if overrides.get("idss", "not-set") is None:
                    self.assertIn("required", body.lower())
                self.assertGreater(len(body), 100)

    def test_unknown_case_in_get_returns_400(self):
        response = self.client.get("/?case=EE99")
        self.assert_clean_400(response)

    def test_unknown_case_in_post_returns_400(self):
        values = _defaults("EE02")
        values["case"] = "EE99"
        values = {key: str(value) for key, value in values.items()}
        self.assert_clean_400(self.client.post("/analyze", data=values))

    def test_empty_post_returns_400(self):
        self.assert_clean_400(self.client.post("/analyze", data={}))

    def test_script_payloads_are_escaped(self):
        payload = "<script>alert(1)</script>"
        resp_get = self.client.get("/?case={}".format(payload))
        body_get = self.assert_clean_400(resp_get)
        self.assertNotIn(payload, body_get)
        self.assertIn("&lt;script&gt;", body_get)

        values = {key: str(value) for key, value in _defaults("EE02").items()}
        values["case"] = "EE02"
        values["vdd"] = payload
        resp_post = self.client.post("/analyze", data=values)
        body_post = self.assert_clean_400(resp_post)
        self.assertNotIn(payload, body_post)
        self.assertIn("&lt;script&gt;", body_post)

        values["vdd"] = "15"
        values["case"] = payload
        resp_case = self.client.post("/analyze", data=values)
        body_case = self.assert_clean_400(resp_case)
        self.assertNotIn(payload, body_case)
        self.assertIn("&lt;script&gt;", body_case)


class HealthTest(unittest.TestCase):
    def test_health_returns_ok_json(self):
        app = create_app()
        client = app.test_client()
        response = client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})


if __name__ == "__main__":
    unittest.main()
