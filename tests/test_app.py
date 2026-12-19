import unittest
from app import app, calculate_gpa

class GpaCalculatorTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_health_endpoint(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "ok")

    def test_cumulative_gpa(self):
        response = self.client.post("/api/cumulative", json={
            "scale": 5, "previous_gpa": 3, "previous_hours": 30,
            "semester_gpa": 4, "semester_hours": 30
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["gpa"], 3.5)

    def test_weighted_average(self):
        result = calculate_gpa(5, [
            {"name": "Math", "grade": 4, "weight": 3},
            {"name": "IT", "grade": 5, "weight": 2},
        ])
        self.assertEqual(result["gpa"], 4.4)
        self.assertEqual(result["total_hours"], 5)

    def test_rejects_grade_above_scale(self):
        with self.assertRaises(ValueError):
            calculate_gpa(4, [{"name": "Math", "grade": 5, "weight": 3}])

    def test_target_calculation(self):
        response = self.client.post("/api/target", json={
            "scale": 5, "current_gpa": 3, "completed_hours": 60,
            "target_gpa": 4, "remaining_hours": 60
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["required"], 5)

    def test_final_exam_grade_required(self):
        response = self.client.post("/api/final-grade", json={
            "coursework_earned": 32, "final_max": 60, "target_total": 90
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["required"], 58)
        self.assertTrue(response.get_json()["possible"])

    def test_final_exam_target_can_be_impossible(self):
        response = self.client.post("/api/final-grade", json={
            "coursework_earned": 20, "final_max": 40, "target_total": 90
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["possible"])

    def test_final_exam_rejects_invalid_values(self):
        response = self.client.post("/api/final-grade", json={
            "coursework_earned": 110, "final_max": 60, "target_total": 90
        })
        self.assertEqual(response.status_code, 400)

    def test_rejects_non_finite_grade(self):
        with self.assertRaises(ValueError):
            calculate_gpa(5, [{"name": "Math", "grade": float("nan"), "weight": 3}])

    def test_rejects_zero_course_hours(self):
        with self.assertRaises(ValueError):
            calculate_gpa(5, [{"name": "Math", "grade": 4, "weight": 0}])

    def test_calculate_endpoint_rejects_too_many_courses(self):
        response = self.client.post("/api/calculate", json={
            "scale": 5,
            "courses": [{"name": f"Course {i}", "grade": 4, "weight": 3}
                        for i in range(31)]
        })
        self.assertEqual(response.status_code, 400)

    def test_target_endpoint_rejects_invalid_scale(self):
        response = self.client.post("/api/target", json={
            "scale": 10, "current_gpa": 3, "completed_hours": 30,
            "target_gpa": 4, "remaining_hours": 30
        })
        self.assertEqual(response.status_code, 400)

    def test_what_if_projection(self):
        response = self.client.post("/api/what-if", json={
            "scale": 5,
            "courses": [{"name": "Math", "grade": 3, "weight": 3}],
            "changes": [{"index": 0, "grade": 5}]
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["projected_gpa"], 5)

if __name__ == "__main__":
    unittest.main()
