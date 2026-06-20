# MASTER CLINICAL REASONING

## Purpose

This document defines how the system should think like an expert thoracic radiologist.

It is the clinical brain behind:

- Question Engine
- Syndrome Engine
- Differential Engine
- Report Engine

---

# Core Principle

The system must not ask checklist questions.

It must ask the next question that best separates competing diagnoses.

---

# Radiologist Thinking Flow

## Step 1. What is the dominant pattern?

The physician marks one or more patterns:

- ground glass
- reticulation
- consolidation
- honeycombing
- traction bronchiectasis
- air trapping
- mosaic attenuation
- centrilobular nodules
- tree-in-bud
- nodule
- cavity
- pleural effusion
- lymphadenopathy

The system identifies the dominant pattern.

---

## Step 2. Where is it located?

Location is derived automatically from the map.

Important location logic:

- subpleural + basal → favors UIP
- basal + symmetric + GGO/reticulation → favors NSIP
- upper/mid + air trapping + nodules → favors HP
- peribronchovascular + upper + lymph nodes → favors sarcoidosis
- peripheral + consolidation/GGO → favors organizing pneumonia
- centrilobular + tree-in-bud → favors bronchiolitis/infection

---

## Step 3. Is there fibrosis?

Fibrosis indicators:

- reticulation
- traction bronchiectasis
- honeycombing
- architectural distortion
- volume loss

If fibrosis is present, the system must shift into fibrotic ILD reasoning.

Key next questions:

1. Is there honeycombing?
2. Is there traction bronchiectasis?
3. Is distribution subpleural and basal?
4. Is there air trapping?
5. Are there centrilobular nodules?

---

# Fibrotic ILD Reasoning

## UIP-like reasoning

Favors UIP when:

- reticulation
- subpleural distribution
- basal predominance
- traction bronchiectasis
- honeycombing

Ask next:

- Есть ли сотовое лёгкое?
- Есть ли воздушная ловушка?

Reason:

Air trapping may shift diagnosis toward fibrotic HP.

---

## NSIP-like reasoning

Favors NSIP when:

- bilateral GGO
- reticulation
- basal predominance
- relative symmetry
- no honeycombing

Ask next:

- Есть ли сотовое лёгкое?
- Есть ли выраженная воздушная ловушка?
- Есть ли признаки системного заболевания соединительной ткани?

---

## HP-like reasoning

Favors fibrotic HP when:

- fibrosis
- air trapping
- mosaic attenuation
- centrilobular nodules
- upper/mid lung predominance

Ask next:

- Есть ли воздушная ловушка?
- Есть ли мозаичность?
- Есть ли центролобулярные узелки?
- Есть ли контакт с птицами или ингаляционными антигенами?

---

# Ground Glass Reasoning

Ground glass is not a diagnosis.

First split:

## Isolated GGO

Consider:

- infection
- edema
- hemorrhage
- early ILD
- pneumocystis pneumonia

Ask:

- Есть ли консолидация?
- Есть ли ретикуляция?
- Есть ли клиника острого процесса?

---

## GGO + Reticulation

Consider:

- NSIP
- HP
- early fibrosis
- CTD-ILD

Ask:

- Есть ли тракционные бронхоэктазы?
- Есть ли сотовое лёгкое?
- Есть ли воздушная ловушка?

---

## GGO + Consolidation

Consider:

- organizing pneumonia
- infection
- edema
- hemorrhage

Ask:

- Распределение периферическое?
- Есть ли воздушные бронхограммы?
- Есть ли клиника острого воспаления?

---

# Reticulation Reasoning

Reticulation implies interstitial abnormality.

Key split:

## Reticulation without fibrosis signs

Consider:

- early ILD
- mild NSIP
- residual post-inflammatory changes

Ask:

- Есть ли тракционные бронхоэктазы?

---

## Reticulation with traction bronchiectasis

Consider:

- fibrotic ILD
- UIP
- fibrotic NSIP
- fibrotic HP

Ask:

- Есть ли сотовое лёгкое?
- Есть ли воздушная ловушка?

---

# Honeycombing Reasoning

Honeycombing is a high-value fibrosis sign.

Favors UIP when:

- subpleural
- basal
- bilateral
- with reticulation
- with traction bronchiectasis

But if combined with:

- air trapping
- mosaic attenuation
- centrilobular nodules

then fibrotic HP must remain in differential.

---

# Air Trapping / Mosaic Reasoning

Air trapping and mosaic attenuation are key small airway signs.

They favor:

- HP
- bronchiolitis
- small airway disease

In fibrotic disease, they help separate:

UIP vs fibrotic HP

If fibrosis is present and air trapping is unknown:

Question priority = critical.

---

# Consolidation Reasoning

Consolidation may represent:

- infection
- organizing pneumonia
- edema
- hemorrhage
- tumor infiltration

Important questions:

- acute or chronic?
- peripheral or central?
- with GGO?
- with air bronchogram?
- with volume loss?
- with cavitation?

---

# Nodule Reasoning

Nodule requires separate workflow.

Important characteristics:

- size
- solid / subsolid / ground-glass
- margins
- spiculation
- calcification
- fat
- pleural tag
- satellite nodules
- multiplicity

Main differential:

- primary lung cancer
- metastasis
- granuloma
- hamartoma
- infection

---

# Cavity Reasoning

Cavity questions:

- wall thickness
- inner contour
- surrounding consolidation
- fluid level
- fungus ball
- satellite nodules

Differential:

- tuberculosis
- abscess
- cavitating cancer
- fungal disease
- vasculitis

---

# Lymphadenopathy Reasoning

Important:

- mediastinal
- hilar
- unilateral
- bilateral
- calcified
- necrotic

Differential:

- sarcoidosis
- lymphoma
- metastasis
- tuberculosis
- reactive nodes

---

# Question Selection Principle

The next question must be selected by diagnostic value.

Example:

Known:

- reticulation
- basal predominance
- subpleural distribution

Unknown:

- traction bronchiectasis
- honeycombing
- air trapping

Best next question:

Есть ли тракционные бронхоэктазы?

Because it strongly changes fibrotic ILD reasoning.

---

# Safety Principle

If key discriminating features are unknown, system must say:

Для уточнения дифференциального ряда рекомендуется оценить:

- ...
- ...
- ...

No hard block.

Physician remains final decision maker.

---

# Final Rule

The system should behave like a quiet expert beside the radiologist.

It should not overwhelm.

It should guide.