# Foundation mathematics · content notes

This is a small, original, English-language learning bank written for SkillPath AI, not imported from an exam, student dataset, or licensed workbook. No learner records are included. The intended audience is a learner reviewing introductory mathematics at their own pace.

Each of the six skills has a short lesson, four foundation problems, four practice problems, and four challenge problems. Problems cover arithmetic, fractions, decimals, percentages, algebra and geometry. Each includes a targeted hint, misconception-based alternatives, and a worked explanation. Difficulty bands and prerequisites are editorial judgments, not statistically calibrated assessments.

Prerequisites: Number sense opens Fractions, Algebra and Geometry. Fractions leads to Decimals, which leads to Percentages. The ordering introduces one manageable path; it does not imply a universal curriculum standard or grade level. A mastery estimate from these few questions should guide practice, not certify ability.

The application reads `curriculum.json`. Edit the authored bank in `build_curriculum.py`, run `python data/build_curriculum.py` from the project root and then `python data/verify_curriculum.py`. The validator recomputes the numeric/time answers, checks for mathematically equivalent choices, verifies counts and prerequisites, and catches drift between source and exported JSON. Answer indices in the JSON are zero-based and should stay server-side during practice.
