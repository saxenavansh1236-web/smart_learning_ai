student_performance.csv  - training data for the performance-prediction model
-----------------------------------------------------------------------------
Source : Cortez, P. (2008). Student Performance. UCI Machine Learning Repository.
         https://doi.org/10.24432/C5TG7T      Licence: CC BY 4.0
Content: 1,044 real students (395 Maths + 649 Portuguese-language classes) from two Portuguese secondary schools.

Columns (made by prepare_dataset.py from the original UCI files):
  avg_score     mean of period grades G1 and G2, as a percentage     <-> average quiz score in the app
  trend         (G2 - G1) in percentage points                       <-> score trend in the app
  attendance    100 - absences * 100 / 80, at least 0                <-> attendance entered by the teacher
  study_effort  (weekly study time category - 1) / 3 * 100           <-> engagement score in the app
  passed        1 if final grade G3 >= 10 (out of 20), else 0         <-> target

Important: school grades and in-app quiz scores are not the same thing. The app uses quiz results as a
PROXY for these columns, so predictions are estimates and should be used to offer help, not to judge students.

To rebuild the file: download student-mat.csv and student-por.csv from UCI into this folder,
run  python data/prepare_dataset.py , then delete models/predictor.pkl (or run python manage.py train-model).
