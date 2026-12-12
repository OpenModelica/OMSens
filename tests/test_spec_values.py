# Std
import unittest

# Mine
import modelica_interface.build_model as build_model
import modelica_interface.spec_values as spec_values
import mos_writer.calculate_sensitivities_mos_writer as sens_mos_writer
import mos_writer.sweeping_mos_writer as sweeping_mos_writer

# A value that closes the buildModel call and adds a statement of its own to the .mos script
injection_str = '0); system("touch INJECTED"); buildModel(M, startTime=0'


class TestsSpecValues(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(spec_values.numberValue(1900, "x"), 1900)
        self.assertEqual(spec_values.numberValue(0.5, "x"), 0.5)
        self.assertEqual(spec_values.numberValue("2.5", "x"), 2.5)
        for value in [injection_str, "", None, True, [1], "nan", float("inf")]:
            with self.assertRaises(spec_values.InvalidSpecValueException):
                spec_values.numberValue(value, "x")

    def test_integers(self):
        self.assertEqual(spec_values.integerValue(300, "x"), 300)
        self.assertEqual(spec_values.integerValue(300.0, "x"), 300)
        for value in [injection_str, 1.5, "300); system(\"x\""]:
            with self.assertRaises(spec_values.InvalidSpecValueException):
                spec_values.integerValue(value, "x")

    def test_class_names(self):
        for value in ["Model", "Modelica.Blocks.Examples.PID_Controller", "_a1.b_2"]:
            self.assertEqual(spec_values.classNameValue(value, "x"), value)
        for value in ["", "M); system(\"x\"); buildModel(M", "M.", ".M", "1M", "M N", "M\n", 1]:
            with self.assertRaises(spec_values.InvalidSpecValueException):
                spec_values.classNameValue(value, "x")

    def test_variable_names(self):
        for value in ["x", "body.r[1]", "m[2,3].x", "a.b.c"]:
            self.assertEqual(spec_values.variableNameValue(value, "x"), value)
        for value in ["", "x; touch INJECTED", "x`id`", "x$(id)", "x y", "x[", "x[a]", "x\"", None]:
            with self.assertRaises(spec_values.InvalidSpecValueException):
                spec_values.variableNameValue(value, "x")

    def test_file_paths(self):
        for value in ["/tmp/model.mo", "C:\\models\\my model.mo"]:
            self.assertEqual(spec_values.filePathValue(value, "x"), value)
        for value in ["", "m.mo\"); system(\"x", "m.mo\nsystem(\"x\");", None]:
            with self.assertRaises(spec_values.InvalidSpecValueException):
                spec_values.filePathValue(value, "x")

    def test_builder_rejects_values_that_add_statements(self):
        valid_kwargs = {"model_name": "M", "start_time": 0, "stop_time": 2, "model_file_path": "/tmp/M.mo"}
        # The valid values are accepted and give one buildModel call and no system call
        mos_script_str = build_model.ModelicaModelBuilder(**valid_kwargs).mosScriptString()
        self.assertEqual(mos_script_str.count("buildModel("), 1)
        self.assertNotIn("system(", mos_script_str)
        self.assertIn("buildModel(M, startTime=0,stopTime=2,", mos_script_str)
        # Each of the values is rejected if it is not of the expected kind
        invalid_values = {
            "model_name": 'M); system("touch INJECTED"); buildModel(M',
            "start_time": injection_str,
            "stop_time": injection_str,
            "model_file_path": '/tmp/M.mo"); system("touch INJECTED"); loadFile("/tmp/M.mo',
            "number_of_intervals": '300); system("touch INJECTED"); buildModel(M',
        }
        for arg_name, invalid_value in invalid_values.items():
            kwargs = dict(valid_kwargs)
            kwargs[arg_name] = invalid_value
            with self.assertRaises(spec_values.InvalidSpecValueException, msg=arg_name):
                build_model.ModelicaModelBuilder(**kwargs)

    def test_mos_writers_reject_values_that_add_statements(self):
        for writer in [sens_mos_writer, sweeping_mos_writer]:
            self.assertIn("buildModel(M, startTime=0,stopTime=2,",
                          writer.strForLoadingAndBuilding("/tmp/M.mo", "M", 0, 2))
            with self.assertRaises(spec_values.InvalidSpecValueException):
                writer.strForLoadingAndBuilding("/tmp/M.mo", "M", injection_str, 2)
            with self.assertRaises(spec_values.InvalidSpecValueException):
                writer.strForLoadingAndBuilding("/tmp/M.mo", 'M); system("x"); buildModel(M', 0, 2)
        with self.assertRaises(spec_values.InvalidSpecValueException):
            sens_mos_writer.paramInfoForPos([{"name": 'p", "1", "x"); system("x', "initial_val": 1}], 5, 0)
