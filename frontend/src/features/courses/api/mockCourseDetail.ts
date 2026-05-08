// src/features/courses/data/mockCourseDetails.ts

import type { CourseDetails } from "../types/course.type";

export const MOCK_COURSE_DETAILS: CourseDetails[] = [
  {
    id: 1,
    code: "BIO-102",
    ueCode: "UE 2.1",
    status: "published",
    docMode: "classic",
    title: "Anatomie et Physiologie du Système Cardiaque",
    coverImage: "/src/assets/image_1.jpg",
    shortDescription:
      "Cours fondamental sur l’anatomie cardiaque, la circulation et les grands principes physiologiques du cœur.",
    description:
      "Ce cours explore l’organisation anatomique du cœur, la dynamique circulatoire et les mécanismes essentiels de la physiologie cardiovasculaire. Il permet aux étudiants infirmiers de consolider leurs bases scientifiques afin de comprendre les situations cliniques liées au système cardiaque.",
    learningObjectives: [
      "Identifier les structures anatomiques principales du cœur.",
      "Comprendre la circulation sanguine systémique et pulmonaire.",
      "Relier les bases physiologiques aux situations cliniques courantes.",
    ],
    academicYear: "2023-2024",
    semester: "S1",
    instructorName: "Dr. Anne-Sophie Durand",
    credits: 4,
    estimatedHours: 120,
    sections: [
      {
        id: 101,
        order: 1,
        title: "Structure anatomique du cœur",
        shortDescription: "Chambres cardiaques, valves et gros vaisseaux.",
      },
      {
        id: 102,
        order: 2,
        title: "Physiologie de la contraction",
        shortDescription: "Cycle cardiaque, systole, diastole et conduction.",
      },
      {
        id: 103,
        order: 3,
        title: "Circulation et hémodynamique",
        shortDescription: "Débit cardiaque et régulation circulatoire.",
      },
    ],
    sources: [
      {
        id: 1001,
        name: "Anatomie_cardiaque.pdf",
        type: "pdf",
        sizeLabel: "6.2 MB",
      },
      {
        id: 1002,
        name: "Physiologie_cardiovasculaire.pptx",
        type: "slide",
        sizeLabel: "2.4 MB",
      },
    ],
    versions: [
      {
        id: 1,
        label: "V2.1 (Current)",
        status: "current",
        updatedAt: "Updated Oct 14, 2023",
        updatedBy: "Anne-Sophie D.",
      },
      {
        id: 2,
        label: "V2.0 (Archived)",
        status: "archived",
        updatedAt: "Archived Sept 03, 2023",
        updatedBy: "System",
      },
    ],
  },
  {
    id: 2,
    code: "PHARM-402",
    ueCode: "UE 2.11",
    status: "published",
    docMode: "classic",
    title: "Advanced Clinical Pharmacology in Acute Care",
    coverImage: "/src/assets/image_2.jpg",
    shortDescription:
      "This course examines pharmacological principles for advanced nursing in acute care.",
    description:
      "This comprehensive module provides an in-depth analysis of high-stakes pharmacotherapy used in critical care environments. Students will master the mechanisms of action, therapeutic indications, and contraindications of complex drug classes, focusing specifically on emergency and intensive care scenarios.",
    learningObjectives: [
      "Integrate pharmacokinetics and pharmacodynamics principles into patient assessment and monitoring in acute care settings.",
      "Evaluate drug-drug interactions and adverse effects in poly-medicated critically ill patients.",
      "Master advanced dosage calculations and titration protocols for continuous intravenous infusions.",
    ],
    academicYear: "2024",
    semester: "S1",
    instructorName: "Dr. Sarah Vance",
    credits: 4,
    estimatedHours: 120,
    sections: [
      {
        id: 201,
        order: 1,
        title: "Module 01: Pharmacokinetics",
        shortDescription: "Core absorption and distribution models in sepsis.",
      },
      {
        id: 202,
        order: 2,
        title: "Module 02: Pharmacodynamics",
        shortDescription: "Receptor-ligand kinetics and dose-response in shock.",
      },
      {
        id: 203,
        order: 3,
        title: "Module 03: Vasoactive Agent Management",
        shortDescription: "Titration strategies for vasopressors and inotropes.",
      },
    ],
    sources: [
      {
        id: 2001,
        name: "Acute Care Pharmacology.pdf",
        type: "pdf",
        sizeLabel: "4.8 MB",
      },
      {
        id: 2002,
        name: "Emergency Dosing Slides.pptx",
        type: "slide",
        sizeLabel: "2.1 MB",
      },
    ],
    versions: [
      {
        id: 3,
        label: "V3.2 (Current)",
        status: "current",
        updatedAt: "Modified 2 days ago",
        updatedBy: "SV",
      },
      {
        id: 4,
        label: "V3.1 (Archived)",
        status: "archived",
        updatedAt: "Archived Sept 19, 2023",
        updatedBy: "SV",
      },
    ],
  },
  {
    id: 3,
    code: "ETH-101",
    ueCode: "UE 1.3",
    status: "published",
    docMode: "classic",
    title: "Droit, Déontologie et Éthique Professionnelle",
    coverImage: "/src/assets/logo_app.png",
    shortDescription:
      "Repères juridiques et éthiques pour encadrer les pratiques professionnelles infirmières.",
    description:
      "Ce cours introduit les bases du droit en santé, les responsabilités professionnelles et les principes déontologiques. Il aide l’étudiant à articuler cadre réglementaire, posture éthique et prise de décision dans les pratiques de soin.",
    learningObjectives: [
      "Identifier les grands principes juridiques applicables à l’exercice infirmier.",
      "Comprendre les obligations déontologiques de la profession.",
      "Analyser des situations de soins sous l’angle éthique.",
    ],
    academicYear: "2023-2024",
    semester: "S1",
    instructorName: "Marie Lenoir",
    credits: 3,
    estimatedHours: 90,
    sections: [
      {
        id: 301,
        order: 1,
        title: "Cadre légal du soin",
        shortDescription: "Responsabilités et textes fondateurs.",
      },
      {
        id: 302,
        order: 2,
        title: "Déontologie infirmière",
        shortDescription: "Principes et obligations professionnelles.",
      },
      {
        id: 303,
        order: 3,
        title: "Réflexion éthique",
        shortDescription: "Dilemmes et analyse de situations de soin.",
      },
    ],
    sources: [
      {
        id: 3001,
        name: "Droit_et_deontologie.pdf",
        type: "pdf",
        sizeLabel: "3.7 MB",
      },
    ],
    versions: [
      {
        id: 5,
        label: "V1.4 (Current)",
        status: "current",
        updatedAt: "Updated Dec 02, 2023",
        updatedBy: "Marie L.",
      },
    ],
  },
  {
    id: 4,
    code: "PSY-205",
    ueCode: "UE 4.2",
    status: "urgent",
    docMode: "slide",
    title: "Psychologie Médicale et Relation d’Aide",
    coverImage: "/src/assets/image_1.jpg",
    shortDescription:
      "Approche de la relation d’aide, posture soignante et fondements de la psychologie clinique.",
    description:
      "Ce cours aborde les bases de la psychologie médicale et les dimensions humaines de la relation de soin. Il insiste sur l’écoute, la communication thérapeutique et la posture réflexive du soignant.",
    learningObjectives: [
      "Comprendre les fondements de la relation d’aide.",
      "Identifier les mécanismes psychologiques en jeu dans le soin.",
      "Développer une posture de communication adaptée.",
    ],
    academicYear: "2023-2024",
    semester: "S2",
    instructorName: "Claire Martin",
    credits: 2,
    estimatedHours: 60,
    sections: [
      {
        id: 401,
        order: 1,
        title: "Bases de psychologie médicale",
        shortDescription: "Repères pour comprendre le vécu du patient.",
      },
      {
        id: 402,
        order: 2,
        title: "Communication thérapeutique",
        shortDescription: "Écoute active et posture relationnelle.",
      },
    ],
    sources: [
      {
        id: 4001,
        name: "Relation_aide_intro.pdf",
        type: "pdf",
        sizeLabel: "1.8 MB",
      },
    ],
    versions: [
      {
        id: 6,
        label: "V1.1 (Current)",
        status: "current",
        updatedAt: "Updated Dec 05, 2023",
        updatedBy: "Claire M.",
      },
    ],
  },
  {
    id: 5,
    code: "PED-110",
    ueCode: "UE 3.2",
    status: "published",
    docMode: "classic",
    title: "Pediatric Milestones",
    coverImage: "/src/assets/image_2.jpg",
    shortDescription:
      "Développement de l’enfant, repères cliniques et surveillance pédiatrique.",
    description:
      "Ce cours présente les grandes étapes du développement de l’enfant, les points de vigilance en clinique pédiatrique et la surveillance adaptée à l’âge.",
    learningObjectives: [
      "Repérer les grandes étapes du développement pédiatrique.",
      "Identifier les signes d’alerte cliniques selon l’âge.",
      "Adapter la surveillance et l’accompagnement des familles.",
    ],
    academicYear: "2023-2024",
    semester: "S2",
    instructorName: "Dr. Léa Bernard",
    credits: 3,
    estimatedHours: 80,
    sections: [
      {
        id: 501,
        order: 1,
        title: "Développement du nourrisson",
        shortDescription: "Repères physiologiques et comportementaux.",
      },
      {
        id: 502,
        order: 2,
        title: "Croissance et surveillance",
        shortDescription: "Suivi pédiatrique et prévention.",
      },
    ],
    sources: [
      {
        id: 5001,
        name: "Pediatrics_milestones.pdf",
        type: "pdf",
        sizeLabel: "2.7 MB",
      },
    ],
    versions: [
      {
        id: 7,
        label: "V2.0 (Current)",
        status: "current",
        updatedAt: "Updated Dec 09, 2023",
        updatedBy: "Léa B.",
      },
    ],
  },
  {
    id: 6,
    code: "URG-401",
    ueCode: "UE 5.4",
    status: "draft",
    docMode: "slide",
    title: "Emergency Protocol: ACLS",
    coverImage: "/src/assets/logo_app_1.png",
    shortDescription:
      "Protocoles d’urgence avancés, prise en charge initiale et coordination des soins critiques.",
    description:
      "This module focuses on emergency protocols, ACLS fundamentals, and coordinated response in critical care situations. It is designed to support rapid assessment and structured intervention.",
    learningObjectives: [
      "Recognize life-threatening emergencies rapidly.",
      "Apply ACLS algorithms in structured scenarios.",
      "Coordinate emergency response and monitor interventions.",
    ],
    academicYear: "2023-2024",
    semester: "S4",
    instructorName: "Dr. Michael Reed",
    credits: 5,
    estimatedHours: 140,
    sections: [
      {
        id: 601,
        order: 1,
        title: "Initial Assessment",
        shortDescription: "Rapid evaluation and stabilization priorities.",
      },
      {
        id: 602,
        order: 2,
        title: "ACLS Algorithms",
        shortDescription: "Structured emergency pathways and drug use.",
      },
      {
        id: 603,
        order: 3,
        title: "Team Coordination",
        shortDescription: "Communication and leadership in acute care.",
      },
    ],
    sources: [
      {
        id: 6001,
        name: "ACLS_protocols.pdf",
        type: "pdf",
        sizeLabel: "5.1 MB",
      },
      {
        id: 6002,
        name: "Emergency_team_flow.pptx",
        type: "slide",
        sizeLabel: "1.9 MB",
      },
    ],
    versions: [
      {
        id: 8,
        label: "V0.9 (Draft)",
        status: "current",
        updatedAt: "Updated Dec 11, 2023",
        updatedBy: "Michael R.",
      },
    ],
  },
  {
    id: 7,
    code: "BIO-220",
    ueCode: "UE 2.2",
    status: "published",
    docMode: "classic",
    title: "Lab Value Masterlist",
    coverImage: "/src/assets/image_1.jpg",
    shortDescription:
      "Valeurs biologiques de référence, interprétation clinique et surveillance infirmière.",
    description:
      "Ce cours fournit une synthèse structurée des valeurs biologiques usuelles, de leur interprétation clinique et de leur intérêt dans la surveillance infirmière quotidienne.",
    learningObjectives: [
      "Connaître les principales valeurs biologiques de référence.",
      "Interpréter les anomalies les plus fréquentes.",
      "Relier les résultats biologiques à la surveillance clinique.",
    ],
    academicYear: "2023-2024",
    semester: "S2",
    instructorName: "Pr. Julie Moreau",
    credits: 3,
    estimatedHours: 75,
    sections: [
      {
        id: 701,
        order: 1,
        title: "Hématologie",
        shortDescription: "Numération et grands repères biologiques.",
      },
      {
        id: 702,
        order: 2,
        title: "Ionogramme et biochimie",
        shortDescription: "Lecture clinique des paramètres usuels.",
      },
    ],
    sources: [
      {
        id: 7001,
        name: "Lab_values_masterlist.pdf",
        type: "pdf",
        sizeLabel: "3.1 MB",
      },
    ],
    versions: [
      {
        id: 9,
        label: "V1.8 (Current)",
        status: "current",
        updatedAt: "Updated Dec 15, 2023",
        updatedBy: "Julie M.",
      },
    ],
  },
  {
    id: 8,
    code: "MNT-330",
    ueCode: "UE 4.1",
    status: "draft",
    docMode: "classic",
    title: "Mental Health Ethics",
    coverImage: "/src/assets/logo_app.png",
    shortDescription:
      "Cadres légaux et dilemmes éthiques en psychiatrie et en santé mentale.",
    description:
      "This course explores ethical tensions in psychiatric care, legal frameworks, patient autonomy, and professional responsibility in mental health settings.",
    learningObjectives: [
      "Understand the ethical foundations of mental health care.",
      "Analyze conflicts between autonomy, safety, and consent.",
      "Apply ethical reasoning to psychiatric clinical situations.",
    ],
    academicYear: "2023-2024",
    semester: "S3",
    instructorName: "Dr. Emma Carter",
    credits: 3,
    estimatedHours: 85,
    sections: [
      {
        id: 801,
        order: 1,
        title: "Ethical Foundations",
        shortDescription: "Core principles applied to mental health practice.",
      },
      {
        id: 802,
        order: 2,
        title: "Consent and Autonomy",
        shortDescription: "Balancing patient rights and clinical safety.",
      },
    ],
    sources: [
      {
        id: 8001,
        name: "Mental_health_ethics.pdf",
        type: "pdf",
        sizeLabel: "2.3 MB",
      },
    ],
    versions: [
      {
        id: 10,
        label: "V0.7 (Draft)",
        status: "current",
        updatedAt: "Updated Dec 18, 2023",
        updatedBy: "Emma C.",
      },
    ],
  },
];