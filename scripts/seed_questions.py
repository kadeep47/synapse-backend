#!/usr/bin/env python3
"""
Synapse – Database Seed Script
Seeds the database with real medical quiz questions across multiple topics.

Run with:
    python scripts/seed_questions.py

Requires DATABASE_URL to be set in .env
"""
import asyncio
import sys
import os

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.core.config import settings
# Import ALL models so SQLAlchemy can resolve relationships
from app.db.base import *  # noqa: F401, F403
from app.models.question import Question
from app.utils.enums import ExplanationType

QUESTIONS = [
    # ── ANATOMY ──────────────────────────────────────────────────────────────
    {
        "question_text": "Which nerve is most commonly injured in a fracture of the surgical neck of the humerus?",
        "options": [
            {"key": "A", "text": "Radial nerve"},
            {"key": "B", "text": "Axillary nerve"},
            {"key": "C", "text": "Ulnar nerve"},
            {"key": "D", "text": "Musculocutaneous nerve"},
        ],
        "correct_answers": ["B"],
        "difficulty": "easy",
        "topic_tags": ["anatomy"],
        "explanation_text": "The axillary nerve winds around the surgical neck of the humerus and is vulnerable to injury at this site. It supplies the deltoid and teres minor muscles, and its damage leads to loss of shoulder abduction and a patch of numbness over the lateral shoulder.",
    },
    {
        "question_text": "The Bundle of His is part of which structure?",
        "options": [
            {"key": "A", "text": "Sinoatrial node"},
            {"key": "B", "text": "Atrioventricular node"},
            {"key": "C", "text": "Cardiac conduction system"},
            {"key": "D", "text": "Purkinje fibers only"},
        ],
        "correct_answers": ["C"],
        "difficulty": "easy",
        "topic_tags": ["anatomy", "physiology"],
        "explanation_text": "The Bundle of His (atrioventricular bundle) is part of the cardiac conduction system. It originates from the AV node and divides into left and right bundle branches, transmitting impulses to the ventricles.",
    },
    {
        "question_text": "Which of the following correctly describes the femoral triangle boundaries?",
        "options": [
            {"key": "A", "text": "Inguinal ligament superiorly, sartorius laterally, adductor longus medially"},
            {"key": "B", "text": "Inguinal ligament superiorly, rectus femoris laterally, gracilis medially"},
            {"key": "C", "text": "ASIS to pubic tubercle superiorly, iliopsoas laterally, pectineus medially"},
            {"key": "D", "text": "Inguinal ligament superiorly, biceps femoris laterally, adductor magnus medially"},
        ],
        "correct_answers": ["A"],
        "difficulty": "medium",
        "topic_tags": ["anatomy"],
        "explanation_text": "The femoral triangle is bounded superiorly by the inguinal ligament, laterally by the sartorius muscle, and medially by the adductor longus. Its contents (from lateral to medial) can be remembered as NAVY: Nerve, Artery, Vein, Y-fronts (lymphatics).",
    },
    {
        "question_text": "Which of the following structures pass through the foramen ovale of the skull?",
        "options": [
            {"key": "A", "text": "CN V2 and lesser petrosal nerve"},
            {"key": "B", "text": "CN V3 and lesser petrosal nerve"},
            {"key": "C", "text": "CN V3 and greater petrosal nerve"},
            {"key": "D", "text": "CN IV and accessory meningeal artery"},
        ],
        "correct_answers": ["B"],
        "difficulty": "hard",
        "topic_tags": ["anatomy"],
        "explanation_text": "The foramen ovale transmits the mandibular branch of the trigeminal nerve (CN V3) and the lesser petrosal nerve. Remember: 'V3 leaves through the Oval hole.'",
    },
    # ── PHYSIOLOGY ────────────────────────────────────────────────────────────
    {
        "question_text": "Which of the following best describes the Frank-Starling law of the heart?",
        "options": [
            {"key": "A", "text": "Increased heart rate increases stroke volume proportionally"},
            {"key": "B", "text": "Stroke volume increases as end-diastolic volume increases within physiological limits"},
            {"key": "C", "text": "Afterload is the primary determinant of stroke volume"},
            {"key": "D", "text": "Cardiac output is independent of venous return"},
        ],
        "correct_answers": ["B"],
        "difficulty": "easy",
        "topic_tags": ["physiology"],
        "explanation_text": "The Frank-Starling law states that the heart's stroke volume increases in response to increased end-diastolic volume (preload). Greater stretch of myocardial fibers leads to a stronger contraction — the heart pumps out what it receives.",
    },
    {
        "question_text": "In a person at rest, which of the following is the most important factor controlling ventilation?",
        "options": [
            {"key": "A", "text": "PaO2"},
            {"key": "B", "text": "PaCO2"},
            {"key": "C", "text": "Blood pH"},
            {"key": "D", "text": "Temperature"},
        ],
        "correct_answers": ["B"],
        "difficulty": "easy",
        "topic_tags": ["physiology"],
        "explanation_text": "PaCO2 is the most important driver of ventilation at rest. Central chemoreceptors in the medulla detect CO2/H+ and are highly sensitive to small changes. Peripheral chemoreceptors respond primarily to hypoxia (PaO2 < 60 mmHg).",
    },
    {
        "question_text": "Glomerular filtration rate (GFR) is most accurately measured using which substance?",
        "options": [
            {"key": "A", "text": "Creatinine"},
            {"key": "B", "text": "Urea"},
            {"key": "C", "text": "Inulin"},
            {"key": "D", "text": "Para-aminohippuric acid (PAH)"},
        ],
        "correct_answers": ["C"],
        "difficulty": "medium",
        "topic_tags": ["physiology"],
        "explanation_text": "Inulin is the gold standard for measuring GFR because it is freely filtered at the glomerulus and neither secreted nor reabsorbed by the tubules. Creatinine is used clinically (slight secretion makes it slightly overestimate GFR). PAH measures renal plasma flow.",
    },
    {
        "question_text": "The oxygen-hemoglobin dissociation curve shifts to the RIGHT in which of the following conditions?",
        "options": [
            {"key": "A", "text": "Decreased temperature"},
            {"key": "B", "text": "Alkalosis"},
            {"key": "C", "text": "Increased 2,3-BPG"},
            {"key": "D", "text": "Fetal hemoglobin"},
        ],
        "correct_answers": ["C"],
        "difficulty": "medium",
        "topic_tags": ["physiology", "biochemistry"],
        "explanation_text": "A rightward shift means decreased O2 affinity and better O2 delivery to tissues. Right shift mnemonic: CADET — CO2↑, Acid↑ (pH↓), 2,3-DPG↑, Exercise, Temperature↑. Fetal Hb and alkalosis cause leftward shift (higher affinity).",
    },
    # ── PHARMACOLOGY ──────────────────────────────────────────────────────────
    {
        "question_text": "Which of the following is a selective beta-1 adrenoceptor antagonist?",
        "options": [
            {"key": "A", "text": "Propranolol"},
            {"key": "B", "text": "Metoprolol"},
            {"key": "C", "text": "Carvedilol"},
            {"key": "D", "text": "Labetalol"},
        ],
        "correct_answers": ["B"],
        "difficulty": "easy",
        "topic_tags": ["pharmacology"],
        "explanation_text": "Metoprolol is a cardioselective (beta-1 selective) beta-blocker. Propranolol is non-selective (blocks beta-1 and beta-2). Carvedilol and labetalol block alpha-1 in addition to beta receptors.",
    },
    {
        "question_text": "Penicillins act by which mechanism?",
        "options": [
            {"key": "A", "text": "Inhibiting DNA gyrase"},
            {"key": "B", "text": "Inhibiting 30S ribosomal subunit"},
            {"key": "C", "text": "Inhibiting cell wall synthesis by binding penicillin-binding proteins"},
            {"key": "D", "text": "Disrupting cell membrane integrity"},
        ],
        "correct_answers": ["C"],
        "difficulty": "easy",
        "topic_tags": ["pharmacology", "microbiology"],
        "explanation_text": "Penicillins are beta-lactam antibiotics that inhibit bacterial cell wall synthesis by irreversibly binding to penicillin-binding proteins (PBPs), which are transpeptidases involved in cross-linking peptidoglycan chains.",
    },
    {
        "question_text": "Which antibiotic should be avoided in pregnancy due to risk of 'grey baby syndrome'?",
        "options": [
            {"key": "A", "text": "Ampicillin"},
            {"key": "B", "text": "Chloramphenicol"},
            {"key": "C", "text": "Erythromycin"},
            {"key": "D", "text": "Azithromycin"},
        ],
        "correct_answers": ["B"],
        "difficulty": "medium",
        "topic_tags": ["pharmacology"],
        "explanation_text": "Chloramphenicol causes grey baby syndrome in neonates and should be avoided in pregnancy. Neonates lack adequate glucuronosyltransferase to conjugate chloramphenicol, leading to accumulation, cardiovascular collapse, and a grey skin discoloration.",
    },
    {
        "question_text": "A patient on warfarin is started on fluconazole. What effect does fluconazole have on warfarin and why?",
        "options": [
            {"key": "A", "text": "Decreases warfarin effect by inducing CYP2C9"},
            {"key": "B", "text": "Increases warfarin effect by inhibiting CYP2C9"},
            {"key": "C", "text": "No significant interaction"},
            {"key": "D", "text": "Decreases warfarin effect by increasing vitamin K"},
        ],
        "correct_answers": ["B"],
        "difficulty": "hard",
        "topic_tags": ["pharmacology"],
        "explanation_text": "Fluconazole is a potent inhibitor of CYP2C9, the enzyme responsible for warfarin metabolism. Inhibition leads to reduced warfarin clearance, elevated plasma levels, and increased anticoagulant effect — risk of bleeding. INR monitoring is essential.",
    },
    # ── PATHOLOGY ─────────────────────────────────────────────────────────────
    {
        "question_text": "Which cell type is characteristically found in Hodgkin lymphoma?",
        "options": [
            {"key": "A", "text": "Reed-Sternberg cells"},
            {"key": "B", "text": "Aschoff cells"},
            {"key": "C", "text": "Langhans giant cells"},
            {"key": "D", "text": "Foam cells"},
        ],
        "correct_answers": ["A"],
        "difficulty": "easy",
        "topic_tags": ["pathology"],
        "explanation_text": "Reed-Sternberg cells are binucleate or multi-nucleate giant cells with prominent 'owl-eye' nucleoli. They are the hallmark of Hodgkin lymphoma. The cells are derived from B lymphocytes.",
    },
    {
        "question_text": "Which type of necrosis is most characteristic of myocardial infarction?",
        "options": [
            {"key": "A", "text": "Liquefactive necrosis"},
            {"key": "B", "text": "Caseous necrosis"},
            {"key": "C", "text": "Coagulative necrosis"},
            {"key": "D", "text": "Fat necrosis"},
        ],
        "correct_answers": ["C"],
        "difficulty": "easy",
        "topic_tags": ["pathology"],
        "explanation_text": "Coagulative necrosis is the typical pattern in myocardial infarction. Protein denaturation preserves cell architecture ('ghost cells') for days. Liquefactive necrosis is seen in brain infarcts and bacterial abscesses. Caseous necrosis is seen in tuberculosis.",
    },
    {
        "question_text": "Dysplasia characterized by loss of normal cell orientation, nuclear pleomorphism, and increased mitoses is called:",
        "options": [
            {"key": "A", "text": "Metaplasia"},
            {"key": "B", "text": "Hyperplasia"},
            {"key": "C", "text": "Anaplasia"},
            {"key": "D", "text": "Atrophy"},
        ],
        "correct_answers": ["C"],
        "difficulty": "medium",
        "topic_tags": ["pathology"],
        "explanation_text": "Anaplasia refers to loss of differentiation in tumor cells — the more anaplastic, the more aggressive. Features include nuclear pleomorphism, prominent nucleoli, atypical mitoses, and tumor giant cells.",
    },
    {
        "question_text": "In a patient with chronic alcohol use, which of the following is the earliest histological change in the liver?",
        "options": [
            {"key": "A", "text": "Cirrhosis"},
            {"key": "B", "text": "Mallory-Denk bodies"},
            {"key": "C", "text": "Steatosis (fatty change)"},
            {"key": "D", "text": "Hepatocellular carcinoma"},
        ],
        "correct_answers": ["C"],
        "difficulty": "easy",
        "topic_tags": ["pathology"],
        "explanation_text": "The earliest and most reversible change in alcoholic liver disease is steatosis (fatty liver), caused by accumulation of triglycerides. Progression goes: Steatosis → Alcoholic hepatitis (Mallory-Denk bodies, neutrophils) → Cirrhosis → HCC risk.",
    },
    # ── BIOCHEMISTRY ──────────────────────────────────────────────────────────
    {
        "question_text": "Which enzyme is deficient in Phenylketonuria (PKU)?",
        "options": [
            {"key": "A", "text": "Tyrosinase"},
            {"key": "B", "text": "Phenylalanine hydroxylase"},
            {"key": "C", "text": "Homogentisate oxidase"},
            {"key": "D", "text": "Fumarylacetoacetase"},
        ],
        "correct_answers": ["B"],
        "difficulty": "easy",
        "topic_tags": ["biochemistry"],
        "explanation_text": "PKU is caused by deficiency of phenylalanine hydroxylase, which converts phenylalanine to tyrosine. Accumulation of phenylalanine causes intellectual disability, seizures, and a musty odor. Treatment: phenylalanine-restricted diet.",
    },
    {
        "question_text": "In the citric acid cycle (Krebs cycle), which step directly produces GTP?",
        "options": [
            {"key": "A", "text": "Isocitrate → α-ketoglutarate"},
            {"key": "B", "text": "Succinyl-CoA → Succinate"},
            {"key": "C", "text": "Fumarate → Malate"},
            {"key": "D", "text": "Malate → Oxaloacetate"},
        ],
        "correct_answers": ["B"],
        "difficulty": "medium",
        "topic_tags": ["biochemistry"],
        "explanation_text": "The conversion of succinyl-CoA to succinate by succinyl-CoA synthetase is the only substrate-level phosphorylation in the Krebs cycle, producing 1 GTP (equivalent to 1 ATP). The other steps produce NADH or FADH2.",
    },
    {
        "question_text": "Which vitamin deficiency causes Wernicke-Korsakoff syndrome?",
        "options": [
            {"key": "A", "text": "Vitamin B12 (cobalamin)"},
            {"key": "B", "text": "Vitamin B6 (pyridoxine)"},
            {"key": "C", "text": "Vitamin B1 (thiamine)"},
            {"key": "D", "text": "Vitamin B3 (niacin)"},
        ],
        "correct_answers": ["C"],
        "difficulty": "easy",
        "topic_tags": ["biochemistry", "medicine"],
        "explanation_text": "Thiamine (B1) deficiency, often seen in alcoholics and malnourished patients, causes Wernicke encephalopathy (confusion, ataxia, oculomotor dysfunction) that can progress to Korsakoff psychosis (confabulation, anterograde amnesia). Treatment: IV thiamine.",
    },
    # ── MICROBIOLOGY ──────────────────────────────────────────────────────────
    {
        "question_text": "Which organism is the most common cause of community-acquired pneumonia?",
        "options": [
            {"key": "A", "text": "Staphylococcus aureus"},
            {"key": "B", "text": "Streptococcus pneumoniae"},
            {"key": "C", "text": "Klebsiella pneumoniae"},
            {"key": "D", "text": "Pseudomonas aeruginosa"},
        ],
        "correct_answers": ["B"],
        "difficulty": "easy",
        "topic_tags": ["microbiology"],
        "explanation_text": "Streptococcus pneumoniae (pneumococcus) is the most common cause of community-acquired pneumonia (CAP) in all age groups. It is a gram-positive encapsulated diplococcus. Klebsiella causes CAP in alcoholics; Pseudomonas in nosocomial and CF patients.",
    },
    {
        "question_text": "A Gram-negative rod that is oxidase-positive and produces a blue-green pigment (pyocyanin) is most likely:",
        "options": [
            {"key": "A", "text": "Escherichia coli"},
            {"key": "B", "text": "Haemophilus influenzae"},
            {"key": "C", "text": "Pseudomonas aeruginosa"},
            {"key": "D", "text": "Klebsiella pneumoniae"},
        ],
        "correct_answers": ["C"],
        "difficulty": "easy",
        "topic_tags": ["microbiology"],
        "explanation_text": "Pseudomonas aeruginosa is oxidase-positive, produces pyocyanin (blue-green pigment) and pyoverdin (fluorescent yellow), and has a characteristic fruity or grape-like odor. It is a common opportunistic pathogen in burns, CF, and immunosuppressed patients.",
    },
    {
        "question_text": "Which of the following viruses is associated with Burkitt lymphoma?",
        "options": [
            {"key": "A", "text": "Human Papillomavirus (HPV)"},
            {"key": "B", "text": "Epstein-Barr Virus (EBV)"},
            {"key": "C", "text": "Hepatitis B Virus (HBV)"},
            {"key": "D", "text": "Human herpesvirus 8 (HHV-8)"},
        ],
        "correct_answers": ["B"],
        "difficulty": "medium",
        "topic_tags": ["microbiology", "pathology"],
        "explanation_text": "EBV (HHV-4) is associated with Burkitt lymphoma (c-myc translocation), infectious mononucleosis, nasopharyngeal carcinoma, and Hodgkin lymphoma. HHV-8 causes Kaposi sarcoma. HBV causes hepatocellular carcinoma. HPV causes cervical cancer.",
    },
    # ── MEDICINE ──────────────────────────────────────────────────────────────
    {
        "question_text": "A patient presents with chest pain radiating to the left arm, diaphoresis, and ST-elevation in leads II, III, and aVF. Which coronary artery is most likely occluded?",
        "options": [
            {"key": "A", "text": "Left anterior descending (LAD) artery"},
            {"key": "B", "text": "Left circumflex artery"},
            {"key": "C", "text": "Right coronary artery (RCA)"},
            {"key": "D", "text": "Obtuse marginal artery"},
        ],
        "correct_answers": ["C"],
        "difficulty": "medium",
        "topic_tags": ["medicine", "anatomy"],
        "explanation_text": "ST elevation in leads II, III, aVF indicates inferior STEMI, caused by RCA occlusion in most patients (it supplies the inferior wall of LV and the SA/AV nodes). LAD occlusion causes anterior MI (V1-V4). LCX causes lateral MI (I, aVL, V5-V6).",
    },
    {
        "question_text": "Which of the following is the FIRST-LINE treatment for Type 2 Diabetes Mellitus in a patient without contraindications?",
        "options": [
            {"key": "A", "text": "Insulin glargine"},
            {"key": "B", "text": "Sitagliptin"},
            {"key": "C", "text": "Metformin"},
            {"key": "D", "text": "Glibenclamide"},
        ],
        "correct_answers": ["C"],
        "difficulty": "easy",
        "topic_tags": ["medicine", "pharmacology"],
        "explanation_text": "Metformin is the first-line agent for T2DM per all major guidelines (ADA, NICE). It works by decreasing hepatic glucose production (inhibiting gluconeogenesis) and improving insulin sensitivity. It does not cause hypoglycemia and has cardiovascular benefits.",
    },
    {
        "question_text": "Which triad is characteristic of Cushing's syndrome?",
        "options": [
            {"key": "A", "text": "Weight loss, diarrhea, and skin hyperpigmentation"},
            {"key": "B", "text": "Central obesity, purple striae, and hypertension"},
            {"key": "C", "text": "Exophthalmos, tachycardia, and weight loss"},
            {"key": "D", "text": "Moon face, alopecia, and hypotension"},
        ],
        "correct_answers": ["B"],
        "difficulty": "easy",
        "topic_tags": ["medicine"],
        "explanation_text": "Cushing's syndrome results from excess cortisol. Key features: central obesity, buffalo hump, moon face, purple striae, hypertension, hyperglycemia, osteoporosis, and skin thinning. Exophthalmos + weight loss = hyperthyroidism. Hyperpigmentation = Addison's disease.",
    },
    # ── SURGERY ───────────────────────────────────────────────────────────────
    {
        "question_text": "A 45-year-old patient presents with an obstructed right inguinal hernia. Which of the following is the most dangerous immediate complication?",
        "options": [
            {"key": "A", "text": "Hydrocele formation"},
            {"key": "B", "text": "Strangulation with bowel ischemia"},
            {"key": "C", "text": "Varicocele formation"},
            {"key": "D", "text": "Testicular atrophy"},
        ],
        "correct_answers": ["B"],
        "difficulty": "medium",
        "topic_tags": ["surgery"],
        "explanation_text": "Strangulation is the most serious complication of an obstructed hernia, where the blood supply to the herniated bowel is compromised, leading to ischemia, necrosis, and perforation. This requires emergency surgery.",
    },
    {
        "question_text": "Murphy's sign is positive in which condition?",
        "options": [
            {"key": "A", "text": "Appendicitis"},
            {"key": "B", "text": "Acute cholecystitis"},
            {"key": "C", "text": "Pancreatitis"},
            {"key": "D", "text": "Peptic ulcer disease"},
        ],
        "correct_answers": ["B"],
        "difficulty": "easy",
        "topic_tags": ["surgery", "medicine"],
        "explanation_text": "Murphy's sign is arrest of inspiration on deep palpation of the right hypochondrium. It is positive in acute cholecystitis because the inflamed gallbladder descends to touch the examiner's fingers during inspiration, causing pain.",
    },
    # ── OBSTETRICS ────────────────────────────────────────────────────────────
    {
        "question_text": "A pregnant woman at 32 weeks presents with painless vaginal bleeding, no uterine contractions, and a soft uterus. What is the most likely diagnosis?",
        "options": [
            {"key": "A", "text": "Placental abruption"},
            {"key": "B", "text": "Placenta previa"},
            {"key": "C", "text": "Uterine rupture"},
            {"key": "D", "text": "Preeclampsia"},
        ],
        "correct_answers": ["B"],
        "difficulty": "medium",
        "topic_tags": ["obstetrics"],
        "explanation_text": "Placenta previa presents with painless bright red vaginal bleeding in the second/third trimester, soft non-tender uterus, and abnormal fetal lie. In contrast, placental abruption presents with PAINFUL bleeding, uterine rigidity, and fetal distress.",
    },
    # ── PAEDIATRICS ───────────────────────────────────────────────────────────
    {
        "question_text": "A neonate develops 'boot-shaped' heart on chest X-ray. Which congenital heart disease should be suspected?",
        "options": [
            {"key": "A", "text": "Ventricular septal defect (VSD)"},
            {"key": "B", "text": "Tetralogy of Fallot"},
            {"key": "C", "text": "Transposition of great arteries"},
            {"key": "D", "text": "Patent ductus arteriosus"},
        ],
        "correct_answers": ["B"],
        "difficulty": "medium",
        "topic_tags": ["paediatrics", "anatomy"],
        "explanation_text": "Tetralogy of Fallot (TOF) classically shows a 'boot-shaped' (coeur en sabot) heart on CXR due to RV hypertrophy and concave main pulmonary artery. TOF = VSD + Overriding aorta + Pulmonary stenosis + RV hypertrophy. It's the most common cyanotic CHD.",
    },
    # ── PSYCHIATRY ────────────────────────────────────────────────────────────
    {
        "question_text": "Which of the following is a first-generation (typical) antipsychotic?",
        "options": [
            {"key": "A", "text": "Clozapine"},
            {"key": "B", "text": "Risperidone"},
            {"key": "C", "text": "Haloperidol"},
            {"key": "D", "text": "Quetiapine"},
        ],
        "correct_answers": ["C"],
        "difficulty": "easy",
        "topic_tags": ["psychiatry", "pharmacology"],
        "explanation_text": "Haloperidol is a typical (first-generation) antipsychotic that primarily blocks D2 receptors. Clozapine, risperidone, and quetiapine are atypical (second-generation) antipsychotics with additional 5-HT2A antagonism and lower EPS risk.",
    },
    {
        "question_text": "A patient who experienced a traumatic event re-experiences it through nightmares and flashbacks, avoids related stimuli, and shows hyperarousal for more than 1 month. What is the diagnosis?",
        "options": [
            {"key": "A", "text": "Acute stress disorder"},
            {"key": "B", "text": "Generalized anxiety disorder"},
            {"key": "C", "text": "Post-traumatic stress disorder (PTSD)"},
            {"key": "D", "text": "Adjustment disorder"},
        ],
        "correct_answers": ["C"],
        "difficulty": "medium",
        "topic_tags": ["psychiatry"],
        "explanation_text": "PTSD diagnosis requires: exposure to traumatic event, intrusion symptoms (flashbacks/nightmares), avoidance, negative cognitions/mood, hyperarousal — all lasting >1 month causing functional impairment. Acute stress disorder = same criteria but lasting 3 days to 1 month.",
    },
    # ── COMMUNITY MEDICINE ────────────────────────────────────────────────────
    {
        "question_text": "What does sensitivity of a diagnostic test measure?",
        "options": [
            {"key": "A", "text": "Proportion of true negatives correctly identified"},
            {"key": "B", "text": "Proportion of true positives correctly identified"},
            {"key": "C", "text": "Probability that a positive test result is truly positive"},
            {"key": "D", "text": "Proportion of false positives"},
        ],
        "correct_answers": ["B"],
        "difficulty": "easy",
        "topic_tags": ["community_medicine"],
        "explanation_text": "Sensitivity = TP / (TP + FN). A sensitive test detects all true positives — low false negative rate. Mnemonic: SensNout — a Sensitive test, when Negative, rules OUT disease. Specificity = TN / (TN + FP). SpPin — a Specific test, when Positive, rules IN disease.",
    },
    {
        "question_text": "In a clinical trial, if the relative risk (RR) = 0.4 in the treatment group, what is the relative risk reduction (RRR)?",
        "options": [
            {"key": "A", "text": "40%"},
            {"key": "B", "text": "60%"},
            {"key": "C", "text": "0.4%"},
            {"key": "D", "text": "Cannot be determined"},
        ],
        "correct_answers": ["B"],
        "difficulty": "medium",
        "topic_tags": ["community_medicine"],
        "explanation_text": "RRR = 1 - RR = 1 - 0.4 = 0.6 = 60%. The treatment reduces the relative risk of the outcome by 60% compared to the control group. This is different from the absolute risk reduction (ARR), which requires the baseline risk.",
    },
    # ── FORENSIC MEDICINE ────────────────────────────────────────────────────
    {
        "question_text": "Rigor mortis begins within approximately how many hours after death under normal conditions?",
        "options": [
            {"key": "A", "text": "Immediately at time of death"},
            {"key": "B", "text": "2-6 hours"},
            {"key": "C", "text": "24-48 hours"},
            {"key": "D", "text": "72+ hours"},
        ],
        "correct_answers": ["B"],
        "difficulty": "easy",
        "topic_tags": ["forensic_medicine"],
        "explanation_text": "Rigor mortis typically begins 2-6 hours after death, reaches maximum stiffness at 12 hours, and starts to pass off at 24-48 hours. It results from ATP depletion causing actin-myosin cross-bridge formation. Hot temperatures accelerate, cold temperatures slow the process.",
    },
]


async def seed():
    engine = create_async_engine(settings.database_url, echo=False)
    Session = async_sessionmaker(engine, expire_on_commit=False)

    try:
        async with Session() as session:
            # Check if already seeded
            count_result = await session.execute(select(func.count(Question.id)))
            existing = count_result.scalar() or 0
            if existing > 0:
                print(f"✓ Database already has {existing} questions. Skipping seed.")
                return

            print(f"Seeding {len(QUESTIONS)} questions...")
            for i, q_data in enumerate(QUESTIONS):
                question = Question(
                    question_text=q_data["question_text"],
                    options=q_data["options"],
                    correct_answers=q_data["correct_answers"],
                    difficulty=q_data["difficulty"],
                    topic_tags=q_data["topic_tags"],
                    explanation_text=q_data.get("explanation_text"),
                    explanation_type=ExplanationType.STATIC,
                    is_active=True,
                )
                session.add(question)

                if (i + 1) % 10 == 0:
                    print(f"  ... {i + 1}/{len(QUESTIONS)} added")

            await session.commit()
            print(f"\n✅ Successfully seeded {len(QUESTIONS)} questions!")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
