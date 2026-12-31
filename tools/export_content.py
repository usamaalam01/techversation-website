"""export_content.py   builds the website content from the course folders in D:\\Certifications (the private repo).

Writes only website-ready material: JSON data, converted study notes, resized images and the slide decks. No source PDFs, no secrets.
  src/data/site.json                  institutes, courses, modules, parts (YouTube ids, lengths, chapters), facts
  src/data/transcripts/<course>/NN.json   narration scripts per module and part
  src/data/notes/<course>/NN.json     standardized study notes (CSM so far)
  src/data/glossary/<course>.json     key terms (CSM, KCNA)
  public/img/covers, public/img/modules, public/img/notes, public/downloads
Run: python -X utf8 tools/export_content.py     (after tools/fetch_youtube_meta.py)
"""
import json
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from notes_lib import build_notes, SCRUB_LOG  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REPO = Path(r"D:\Certifications")
OC = REPO / "OnlineCourses"
DATA = ROOT / "src" / "data"
PUB = ROOT / "public"
YT = json.loads((DATA / "youtube.json").read_text(encoding="utf-8"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

COURSES = {
    "csm": dict(folder="CSM", institute="scrum-alliance", short="CSM", name="ScrumMaster", title="CSM Exam Prep Masterclass", accent="c-csm",
                desc="The Scrum Guide and the CSM learning objectives, from Scrum theory to situational questions.",
                audience="Anyone preparing for the CSM exam: new Scrum Masters, Product Owners, Developers and managers who work with Scrum teams.",
                sources="The Scrum Guide (November 2020), the Agile Manifesto, the Scrum values and the official CSM learning objectives."),
    "pmp": dict(folder="PMP", institute="pmi", short="PMP", name="Project Management Professional", title="PMP Exam Prep Masterclass", accent="c-pmp",
                desc="The three exam domains and the formulas, from predictive and agile delivery to ethics and AI.",
                audience="Project managers preparing for the PMP exam under the current Exam Content Outline.",
                sources="The PMBOK Guide, 8th Edition and the current PMP Exam Content Outline."),
    "kcna": dict(folder="KCNA", institute="linux-foundation", short="KCNA", name="Kubernetes and Cloud Native Associate", title="KCNA Exam Prep Masterclass", accent="c-kcna",
                 desc="Kubernetes, containers, security, delivery and observability, with the Harbor Books running case.",
                 audience="Engineers, students and career changers preparing for the KCNA exam. No hands-on cluster is needed.",
                 sources="The official KCNA curriculum, the Kubernetes documentation and the CNCF landscape."),
    "cka": dict(folder="CNCF-CKA", institute="linux-foundation", short="CKA", name="Kubernetes Administrator", title="CKA Exam Prep Masterclass", accent="c-cka",
                desc="The hands-on Kubernetes Administrator exam: 113 lab tasks, each run on a real cluster, plus two timed mixed sets.",
                audience="Engineers and administrators preparing for the performance-based CKA exam, who want to practice at a terminal.",
                sources="The official CKA curriculum, the Kubernetes documentation and lab tasks run on a Kubernetes v1.37 test cluster."),
    "cc": dict(folder="ISC2-CC", institute="isc2", short="CC", name="ISC2 Entry-Level Cybersecurity", title="ISC2 CC Exam Prep Masterclass", accent="c-cc",
               desc="The entry-level cybersecurity exam from ISC2: security principles, governance, access control, networks and cloud security, and security operations, with exam-style questions in every module.",
               audience="Career starters, students and IT staff who want a first cybersecurity credential and a clear picture of the five exam domains.",
               sources="The official ISC2 CC exam outline and the ISC2 Code of Ethics, rewritten in our own words."),
    "cdl": dict(folder="GCP-CDL", institute="google-cloud", short="CDL", name="Google Cloud Digital Leader", title="Cloud Digital Leader Exam Prep Masterclass", accent="c-cdl",
                desc="The business-level Google Cloud exam: digital transformation, data, generative and agentic AI, modernization, security and operations, with exam-style questions in every module.",
                audience="Managers, sales and business staff, and anyone who needs to match Google Cloud ideas and products to a company's goals.",
                sources="The official Cloud Digital Leader exam guide and the public Google Cloud documentation, rewritten in our own words."),
    "tf": dict(folder="Terraform-Associate", institute="hashicorp", short="TF-004", name="HashiCorp Terraform Associate", title="Terraform Associate Exam Prep Masterclass", accent="c-tf",
               desc="The Terraform Associate (004) exam: infrastructure as code, providers, state, the core workflow, configuration, modules, drift and import, and HCP Terraform, with configuration examples and exam-style questions in every module.",
               audience="Engineers, operators and students preparing for the Terraform Associate exam who want every objective explained in plain words.",
               sources="The official Terraform Associate (004) exam content list and the Terraform documentation. The configuration examples are checked by hand, not run."),
    "ckad": dict(folder="CNCF-CKAD", institute="linux-foundation", short="CKAD", name="Kubernetes Application Developer", title="CKAD Exam Prep Masterclass", accent="c-ckad",
                 desc="The hands-on Kubernetes Application Developer exam: 106 lab tasks, each run on a real cluster, plus two timed mixed sets.",
                 audience="Developers and engineers preparing for the performance-based CKAD exam, who want to practice at a terminal.",
                 sources="The official CKAD curriculum, the Kubernetes documentation and lab tasks run on a Kubernetes v1.37 test cluster."),
    "aigp": dict(folder="AIGP", institute="iapp", short="AIGP", name="AI Governance Professional", title="AIGP Exam Prep Masterclass", accent="c-aigp",
                 desc="AI governance from foundations and laws to design, release and monitoring of AI systems.",
                 audience="Privacy, legal, risk and technology professionals preparing for the AIGP exam.",
                 sources="The AIGP Body of Knowledge, the laws and standards it names, and their public texts."),
    "cdmp": dict(folder="CDMP", institute="dama", short="CDMP", name="Data Management Professional", title="CDMP Exam Prep Masterclass", accent="c-cdmp",
                 desc="The fourteen DMBOK knowledge areas: governance, architecture, modeling, quality and more.",
                 audience="Data professionals preparing for the CDMP Associate exam.",
                 sources="DAMA-DMBOK, 2nd Edition, and the CDMP exam guidance."),
    "togaf": dict(folder="TOGAF", institute="the-open-group", short="TOGAF", name="TOGAF Enterprise Architecture", title="TOGAF 10 Associate Masterclass", accent="c-togaf",
                  desc="Enterprise architecture and the TOGAF Standard: the ADM, the content framework, governance and the exam.",
                  audience="Architects, analysts and managers preparing for the TOGAF Foundation (Level 1) exam.",
                  sources="The TOGAF Standard, 10th Edition (The Open Group) and the weekly study guides."),
    "clf": dict(folder="AWS-CLF", institute="aws", short="CLF-C02", name="AWS Cloud Practitioner", title="AWS Cloud Practitioner (CLF-C02) Exam Prep Masterclass", accent="c-clf",
                desc="Cloud concepts, security, core AWS services, pricing and support, with the Lantern and Loom running case.",
                audience="Beginners, students, sales and project staff, and career changers preparing for the AWS Cloud Practitioner exam. No hands-on experience is needed.",
                sources="The official AWS Cloud Practitioner (CLF-C02) exam guide and AWS's own documentation."),
    "aif": dict(folder="AWS-AIF", institute="aws", short="AIF-C01", name="AWS AI Practitioner", title="AWS AI Practitioner (AIF-C01) Exam Prep Masterclass", accent="c-aif",
                desc="AI, machine learning and generative AI on AWS: foundation models, prompt engineering, responsible AI and security.",
                audience="Anyone preparing for the AWS AI Practitioner exam, with or without a technical background.",
                sources="The official AWS AI Practitioner (AIF-C01) exam guide and AWS's own documentation."),
    "saa": dict(folder="AWS-SAA", institute="aws", short="SAA-C03", name="AWS Solutions Architect Associate", title="AWS Solutions Architect Associate (SAA-C03) Exam Prep Masterclass", accent="c-saa",
                desc="Secure, resilient, high-performing and cost-optimized architectures, with the Lantern and Loom running case.",
                audience="Engineers and architects preparing for the AWS Solutions Architect Associate exam.",
                sources="The official AWS Solutions Architect Associate (SAA-C03) exam guide and AWS's own documentation."),
    "dea": dict(folder="AWS-DEA", institute="aws", short="DEA-C01", name="AWS Data Engineer Associate", title="AWS Data Engineer Associate (DEA-C01) Exam Prep Masterclass", accent="c-dea",
                desc="Ingest, transform, store, operate and secure data pipelines on AWS, with the Kestrel Freight running case.",
                audience="Data engineers, analysts and developers preparing for the AWS Data Engineer Associate exam.",
                sources="The official AWS Data Engineer Associate (DEA-C01) exam guide and AWS's own documentation."),
    "ccar": dict(folder="Anthropic-CCAR-F", institute="anthropic", short="CCAR-F", name="Claude Architect Foundations", title="Claude Architect Foundations (CCAR-F) Exam Prep Masterclass", accent="c-ccar",
                 desc="Agentic architecture, tool design and MCP, Claude Code workflows, structured output and reliability, with the Birchwood Supply running case.",
                 audience="Solution architects and engineers who build with Claude, the Agent SDK, Claude Code and MCP, and anyone preparing for the Claude Architect Foundations exam.",
                 sources="The official Claude Architect Foundations (CCAR-F) exam guide and Anthropic's own documentation."),
    "ccdv": dict(folder="Anthropic-CCDV-F", institute="anthropic", short="CCDV-F", name="Claude Developer Foundations", title="Claude Developer Foundations (CCDV-F) Exam Prep Masterclass", accent="c-ccdv",
                 desc="The Messages API, agents, model selection, context and prompts, tools and MCP, security and Claude Code, with the Tidewater Insurance running case.",
                 audience="Developers who build, integrate and ship applications with Claude, and anyone preparing for the Claude Developer Foundations exam.",
                 sources="The official Claude Developer Foundations (CCDV-F) exam guide and Anthropic's own documentation."),
    "ccao": dict(folder="Anthropic-CCAO-F", institute="anthropic", short="CCAO-F", name="Claude Associate Foundations", title="Claude Associate Foundations (CCAO-F) Exam Prep Masterclass", accent="c-ccao",
                 desc="Prompting, checking outputs, choosing features and models, Projects and connectors, responsible use and troubleshooting, with the Cedarbrook Outfitters running case.",
                 audience="Professionals who use Claude every day in operations, marketing, project management, education and communications, and anyone preparing for the Claude Associate Foundations exam.",
                 sources="The official Claude Associate Foundations (CCAO-F) exam guide, the Claude Help Center and Anthropic's own documentation."),
    "ccarp": dict(folder="Anthropic-CCAR-P", institute="anthropic", short="CCAR-P", name="Claude Architect Professional", title="Claude Architect Professional (CCAR-P) Exam Prep Masterclass", accent="c-ccarp",
                  desc="Solution design, multi-agent patterns, RAG, integration and authorization, evaluation, governance, compliance and stakeholder work, with the Lumen Advisory running case.",
                  audience="Solution architects, AI and ML engineers and technical leads who design and deliver production Claude solutions, and anyone preparing for the Claude Architect Professional exam.",
                  sources="The official Claude Architect Professional (CCAR-P) exam guide, Anthropic's documentation and engineering articles, and the Model Context Protocol specification."),
    "az900": dict(folder="AZ-900", institute="microsoft", short="AZ-900", name="Microsoft Azure Fundamentals", title="AZ-900 Exam Prep Masterclass", accent="c-az900",
                  desc="Cloud concepts, Azure architecture and services, and management and governance, with exam-style questions in every module.",
                  audience="Students, career changers and IT staff starting with the cloud, and anyone preparing for the AZ-900 exam. No Azure account is needed.",
                  sources="The official AZ-900 study guide and the Microsoft Learn documentation of each service."),
    "sc900": dict(folder="SC-900", institute="microsoft", short="SC-900", name="Microsoft Security, Compliance, and Identity Fundamentals", title="SC-900 Exam Prep Masterclass", accent="c-sc900",
                  desc="Security, compliance and identity concepts, Microsoft Entra, Microsoft security solutions and Microsoft compliance solutions, with exam-style questions in every module.",
                  audience="Students, career changers and IT staff starting with security, and anyone preparing for the SC-900 exam. No Azure account is needed.",
                  sources="The official SC-900 study guide and the Microsoft Learn documentation of each service."),
    "itil": dict(folder="ITIL-Foundation", institute="peoplecert", short="ITIL Foundation", name="ITIL Foundation (Version 5)", title="ITIL Foundation Exam Prep Masterclass", accent="c-itil",
                 desc="Digital product and service management: key terms, value co-creation, the four dimensions, the eight lifecycle activities, the ITIL Value System, guiding principles, practices, continual improvement, value streams, AI, DevOps and PRINCE2, with exam-style questions in every module.",
                 audience="Students, career changers and IT or service staff new to ITIL, and anyone preparing for the ITIL Foundation (Version 5) exam. No prior ITIL knowledge is needed.",
                 sources="The official ITIL Foundation (Version 5) syllabus (PeopleCert) and public ITIL guidance."),
    "prince2": dict(folder="PRINCE2-Foundation", institute="peoplecert", short="PRINCE2 Foundation", name="PRINCE2 7 Foundation", title="PRINCE2 Foundation Exam Prep Masterclass", accent="c-prince2",
                    desc="The PRINCE2 project management method: elements, principles, the people element, the seven practices, the seven processes and the management products, with exam-style questions in every module.",
                    audience="Students, career changers, project team members and aspiring project managers, and anyone preparing for the PRINCE2 7 Foundation exam. No prior project experience is needed.",
                    sources="The official PRINCE2 7 Foundation syllabus (PeopleCert) and public PRINCE2 guidance."),
    "p2p": dict(folder="PRINCE2-Practitioner", institute="peoplecert", short="PRINCE2 Practitioner", name="PRINCE2 7 Practitioner", title="PRINCE2 Practitioner Exam Prep Masterclass", accent="c-p2p",
                desc="Applying and tailoring PRINCE2 in a project scenario: the principles in context, people management, the seven practices and the seven processes, with scenario questions that ask whether an action was appropriate and why.",
                audience="Project managers and team members who hold a PRINCE2 Foundation (or another accepted certification) and are preparing for the open-book PRINCE2 7 Practitioner exam.",
                sources="The official PRINCE2 7 Practitioner syllabus (PeopleCert, version 7.2) and the Foundation course notes; the Official Book is the only material allowed in the exam and is not reproduced."),
    "tgp": dict(folder="TOGAF-Practitioner", institute="the-open-group", short="TOGAF Practitioner", name="TOGAF Enterprise Architecture Practitioner", title="TOGAF 10 Practitioner Exam Prep Masterclass", accent="c-tgp",
                desc="Applying the TOGAF Standard to a business scenario: the ADM phases, stakeholders, governance, risk and security, requirements and the supporting techniques, with scenario questions in which you rank four answers from best to worst.",
                audience="Architects and analysts who know the TOGAF fundamentals (or hold the Foundation level) and are preparing for the open-book TOGAF Enterprise Architecture Part 2 (Practitioner) exam.",
                sources="The official TOGAF Enterprise Architecture Part 2 syllabus (The Open Group, version 4.0) and the TOGAF Standard, 10th Edition; the Standard is the only material allowed in the exam and is not reproduced."),
    "dva": dict(folder="AWS-DVA", institute="aws", short="DVA-C03", name="AWS Developer Associate", title="AWS Developer Associate (DVA-C03) Exam Prep Masterclass", accent="c-dva",
                desc="Developing, securing, deploying, troubleshooting and optimizing applications on AWS: SQS, SNS, EventBridge, Lambda, DynamoDB, IAM, KMS, CI/CD, observability, and the new AI-assisted development and AI security topics, with exam-style questions in every module.",
                audience="Developers with some AWS experience and anyone preparing for the AWS Developer Associate (DVA-C03) exam. Basic programming knowledge is assumed.",
                sources="The official AWS Developer Associate (DVA-C03) exam guide and the AWS documentation of each service."),
    "pl300": dict(folder="PL-300", institute="microsoft", short="PL-300", name="Microsoft Power BI Data Analyst", title="PL-300 Exam Prep Masterclass", accent="c-pl300",
                  desc="Preparing data, modeling with DAX, building and securing reports in Power BI: Power Query, star schemas, time intelligence, Copilot, bookmarks and drillthrough, workspaces, gateways and row-level security, with exam-style questions in every module.",
                  audience="Data analysts, report builders and business users preparing for the PL-300 exam, and anyone who works with Power BI.",
                  sources="The official PL-300 study guide (skills measured as of April 20, 2026) and the Microsoft Learn documentation of Power BI and Microsoft Fabric."),
    "sc200": dict(folder="SC-200", institute="microsoft", short="SC-200", name="Microsoft Security Operations Analyst", title="SC-200 Exam Prep Masterclass", accent="c-sc200",
                  desc="Running security operations with Microsoft Defender XDR and Microsoft Sentinel: automation, data ingestion, detections, incident response and KQL hunting, with exam-style questions in every module.",
                  audience="Security analysts and SOC engineers preparing for the SC-200 exam, and anyone who works with Defender XDR or Sentinel.",
                  sources="The official SC-200 study guide and the Microsoft Learn documentation of Defender XDR, Defender for Endpoint and Microsoft Sentinel."),
    "az104": dict(folder="AZ-104", institute="microsoft", short="AZ-104", name="Microsoft Azure Administrator", title="AZ-104 Exam Prep Masterclass", accent="c-az104",
                  desc="Managing Azure identities and governance, storage, compute, virtual networking, monitoring and backup, with exam-style questions in every module.",
                  audience="Azure administrators and IT professionals with some Azure experience, and anyone preparing for the AZ-104 exam.",
                  sources="The official AZ-104 study guide and the Azure documentation of each service."),
    "netplus": dict(folder="NetworkPlus", institute="comptia", short="N10-009", name="CompTIA Network+", title="CompTIA Network+ (N10-009) Exam Prep Masterclass", accent="c-netplus",
                    desc="Networking concepts, implementation, operations, security and troubleshooting: the OSI model, subnetting, routing, VLANs, wireless, DHCP and DNS, VPNs, attacks and defenses, and the troubleshooting tools, with exam-style questions in every module.",
                    audience="Aspiring network technicians and help desk staff, career changers, and anyone preparing for the CompTIA Network+ (N10-009) exam. No networking experience is required to start.",
                    sources="The official CompTIA Network+ N10-009 exam objectives."),
    "aplus": dict(folder="APlus", institute="comptia", short="220-1201 and 220-1202", name="CompTIA A+", title="CompTIA A+ (220-1201 and 220-1202) Exam Prep Masterclass", accent="c-aplus",
                  desc="Both A+ exams in 33 modules: mobile devices, networking, hardware, virtualization and cloud, operating systems, security, software troubleshooting, operational procedures and the basics of AI, with exam-style questions and recall questions in every module.",
                  audience="Aspiring help desk and IT support technicians, career changers, and anyone preparing for the CompTIA A+ Core 1 (220-1201) and Core 2 (220-1202) exams. No IT experience is required to start.",
                  sources="The official CompTIA A+ 220-1201 and 220-1202 exam objectives."),
    "cissp": dict(folder="CISSP", institute="isc2", short="CISSP", name="ISC2 Information Systems Security Professional", title="CISSP Exam Prep Masterclass", accent="c-cissp",
                  desc="All eight CISSP domains in 32 modules, from governance and risk to software security, with exam-style questions, diagrams and a review of each half of the outline.",
                  audience="Security practitioners and managers preparing for the CISSP exam who want the manager's point of view: risk first, then the control.",
                  sources="The official ISC2 CISSP exam outline."),
    "ai200": dict(folder="AI-200", institute="microsoft", short="AI-200", name="Microsoft Azure AI Cloud Developer", title="AI-200 Exam Prep Masterclass", accent="c-ai200",
                  desc="Developing AI cloud solutions on Azure in 30 modules: containers, Cosmos DB and PostgreSQL with vector search, Redis, Service Bus, Event Grid, Functions, Key Vault, App Configuration, OpenTelemetry and KQL.",
                  audience="Developers who build the back end of AI solutions on Azure. AI-200 replaces the retired AZ-204.",
                  sources="The official Microsoft AI-200 study guide."),
    "ace": dict(folder="GCP-ACE", institute="google-cloud", short="ACE", name="Google Cloud Associate Cloud Engineer", title="Associate Cloud Engineer Exam Prep Masterclass", accent="c-ace",
                desc="The hands-on Google Cloud exam in 29 modules: projects and billing, Compute Engine, GKE, Cloud Run, data products, storage, VPC networks and firewalls, monitoring and logging, IAM and service accounts.",
                audience="IT staff and developers who deploy and operate solutions on Google Cloud and want to pass the Associate Cloud Engineer exam.",
                sources="The official Google Cloud Associate Cloud Engineer exam guide."),
    "psm1": dict(folder="PSM-I", institute="scrum-org", short="PSM I", name="Professional Scrum Master I", title="PSM I Exam Prep Masterclass", accent="c-psm1",
                 desc="The Scrum exam in 20 modules: the Scrum Guide word by word, the three accountabilities, the five events, the artifacts and commitments, forecasting, product value, self-management, coaching and the traps the exam sets.",
                 audience="Scrum Masters, Product Owners, Developers and managers who want to pass the PSM I exam and understand Scrum exactly as the Scrum Guide states it.",
                 sources="The Scrum Guide and the Scrum.org Professional Scrum Master I focus areas."),
    # pending=True: the study notes are published and the video course is "coming soon" (no upload_progress.json yet; the video parts are filled in later)
    "pspo": dict(folder="PSPO-I", institute="scrum-org", pending=True, short="PSPO I", name="Professional Scrum Product Owner I", title="PSPO I Exam Prep Masterclass", accent="c-pspo",
                 desc="The Product Owner exam in 20 modules: the Scrum Guide for Product Owners, stances and anti-patterns, vision and Product Goal, strategy, forecasting, ordering and refining the Product Backlog, discovery, Evidence-Based Management, stakeholders and the traps the exam sets.",
                 audience="Product Owners, Product Managers, Scrum Masters and stakeholders who want to pass the PSPO I exam and manage products with agility.",
                 sources="The Scrum Guide and the Scrum.org Professional Scrum Product Owner I focus areas."),
    "cism": dict(folder="ISACA-CISM", institute="isaca", pending=True, short="CISM", name="ISACA Information Security Manager", title="CISM Exam Prep Masterclass", accent="c-cism",
                 desc="All four CISM domains in 25 modules: governance, risk management, the security program and incident management, taught from the manager's point of view, with exam-style questions and two review modules.",
                 audience="Security managers, aspiring security managers and auditors preparing for the CISM exam who want the business-first view: risk and business goals before the control.",
                 sources="The official ISACA CISM exam content outline."),
    "sc500": dict(folder="SC-500", institute="microsoft", pending=True, short="SC-500", name="Microsoft Cloud and AI Security Engineer", title="SC-500 Exam Prep Masterclass", accent="c-sc500",
                  desc="Securing identity, storage, databases, networking, compute and AI workloads on Azure, and managing security posture with Defender for Cloud and Microsoft Sentinel, in 27 modules with exam-style questions.",
                  audience="Security engineers and Azure administrators preparing for the SC-500 exam, and anyone who secures Azure and AI workloads.",
                  sources="The official Microsoft SC-500 study guide and the Microsoft Learn documentation of each service."),
    "cimp": dict(folder="IMI-CIMP", institute="imi", pending=True, short="CIMP", name="IMI Identity Management Professional", title="CIMP Exam Prep Masterclass", accent="c-cimp",
                 desc="The ten Critical Risk Domains of the CIMP exam in 23 modules: threat management, project management, product selection, software and cloud security, IAM architecture and protocols, IoT and API security, AI, compliance and digital identity guidelines.",
                 audience="Identity and access management practitioners, architects and project leads preparing for the Identity Management Institute CIMP exam.",
                 sources="The public Identity Management Institute CIMP program pages and study guide contents, NIST digital identity guidelines and the standards they name."),
    "cpmai": dict(folder="PMI-CPMAI", institute="pmi", pending=True, short="PMI-CPMAI", name="PMI Professional in Managing AI", title="PMI-CPMAI Exam Prep Masterclass", accent="c-cpmai",
                  desc="Managing AI projects in 22 modules: the phased methodology, business needs and AI feasibility, data needs, model development and evaluation, operationalizing the solution and responsible, trustworthy AI, with exam-style questions.",
                  audience="Project managers, product leaders and AI team leads preparing for the PMI-CPMAI exam.",
                  sources="The official PMI-CPMAI exam content outline and PMI's public AI guidance."),
    "ai901": dict(folder="AI-901", institute="microsoft", short="AI-901", name="Microsoft Azure AI Fundamentals", title="AI-901 Exam Prep Masterclass", accent="c-ai901",
                  desc="AI concepts and building AI solutions with Microsoft Foundry: models, prompts, agents, text, speech, vision and information extraction.",
                  audience="Students, career changers and developers starting with AI on Azure who read basic Python. The retired AI-900 is replaced by this exam.",
                  sources="The official AI-901 study guide, the Microsoft Learn documentation of Microsoft Foundry and Foundry Tools, and Microsoft's responsible AI principles."),
    "sy0801": dict(folder="Security-SY0-801", institute="comptia", short="Security+", name="CompTIA Security+ V8", title="Security+ SY0-801 Exam Prep Masterclass", accent="c-sy0801",
                   desc="All five domains and 27 objectives of the V8 exam: controls, threats, architecture, operations, governance and the new AI risks.",
                   audience="Aspiring security administrators, IT staff and career changers preparing for the Security+ V8 exam (SY0-801).",
                   sources="The official CompTIA Security+ SY0-801 V8 exam objectives, standard security references named in them, and original practice questions."),
    "git": dict(folder="Git-GitHub", institute="training", kind="training", topic="Git", short="Git and GitHub", name="Git and GitHub for Teams", title="Git and GitHub for Teams Training Masterclass", accent="c-git",
                desc="Work confidently in a shared repository: commits, branches, merges and conflicts, rebase, undoing mistakes, remotes, pull requests, branch protection and CODEOWNERS, GitHub Actions workflows and keeping secrets out, with hands-on labs in every module.",
                audience="Developers, operations and data people, students and career changers who work in a team repository. You need basic terminal skills; no Git knowledge is assumed.",
                sources="Every Git command was run for real (Git 2.50.1) in practice repositories. The GitHub features are written from the official GitHub documentation and were not run; the workflow files were checked for syntax."),
    "aigov": dict(folder="AIGovernance", institute="training", kind="training", topic="AI", short="AI Governance", name="AI Governance Masterclass", title="AI Governance Masterclass", accent="c-aigov",
                  desc="From principles and risk to laws, frameworks and a working governance program, built around one running case.",
                  audience="Anyone who builds, buys or oversees AI: governance, risk, legal, product and engineering teams.",
                  sources="Public laws, standards and frameworks, such as the NIST AI Risk Management Framework and ISO/IEC 42001, and the course's own running case."),
}
INSTITUTES = [
    dict(id="pmi", name="PMI", full="Project Management Institute", mono="PMI", certs=["pmp", "cpmai"]),
    dict(id="scrum-alliance", name="Scrum Alliance", full="Scrum Alliance", mono="SA", certs=["csm"]),
    dict(id="iapp", name="IAPP", full="International Association of Privacy Professionals", mono="IAPP", certs=["aigp"]),
    dict(id="linux-foundation", name="Linux Foundation", full="The Linux Foundation and CNCF", mono="LF", certs=["kcna", "cka", "ckad"]),
    dict(id="dama", name="DAMA International", full="Data Management Association International", mono="DAMA", certs=["cdmp"]),
    dict(id="the-open-group", name="The Open Group", full="The Open Group", mono="TOG", certs=["togaf", "tgp"]),
    dict(id="aws", name="AWS", full="Amazon Web Services", mono="AWS", certs=["clf", "aif", "saa", "dea", "dva"]),
    dict(id="anthropic", name="Anthropic", full="Anthropic Partner Academy", mono="ANT", certs=["ccar", "ccdv", "ccao", "ccarp"]),
    dict(id="comptia", name="CompTIA", full="CompTIA", mono="CT", certs=["sy0801", "netplus", "aplus"]),
    dict(id="microsoft", name="Microsoft", full="Microsoft", mono="MS", certs=["az900", "ai901", "sc900", "az104", "sc200", "pl300", "ai200", "sc500"]),
    dict(id="peoplecert", name="PeopleCert", full="PeopleCert (ITIL and PRINCE2)", mono="PC", certs=["itil", "prince2", "p2p"]),
    dict(id="isc2", name="ISC2", full="ISC2, the International Information System Security Certification Consortium", mono="ISC2", certs=["cc", "cissp"]),
    dict(id="google-cloud", name="Google Cloud", full="Google Cloud", mono="GC", certs=["cdl", "ace"]),
    dict(id="scrum-org", name="Scrum.org", full="Scrum.org", mono="SO", certs=["psm1", "pspo"]),
    dict(id="isaca", name="ISACA", full="ISACA", mono="ISACA", certs=["cism"]),
    dict(id="imi", name="Identity Management Institute", full="Identity Management Institute", mono="IMI", certs=["cimp"]),
    dict(id="hashicorp", name="HashiCorp", full="HashiCorp, an IBM company", mono="HC", certs=["tf"]),
    dict(id="training", name="Training", full="Techversation training courses", mono="TV", certs=[], hidden=True),
]
SOON = []      # 'coming soon' cards (slug, institute, short, name, kind, desc); none at the moment
# exam facts: only where the course files carry a statement; the fee and the prerequisite are checked at the source before launch
FACTS = dict(
    csm=dict(questions="50", time="60 min", passing="37 correct (74%)", source="scrumalliance.org", url="https://www.scrumalliance.org/get-certified/scrum-master-track/certified-scrummaster"),
    clf=dict(questions="65", time="90 min", passing="700 of 1,000", source="aws.amazon.com/certification", url="https://aws.amazon.com/certification/"),
    aif=dict(questions="65", time="90 min", passing="700 of 1,000", source="aws.amazon.com/certification", url="https://aws.amazon.com/certification/"),
    saa=dict(questions="65", time="130 min", passing="720 of 1,000", source="aws.amazon.com/certification", url="https://aws.amazon.com/certification/"),
    dea=dict(questions="65", time="130 min", passing="720 of 1,000", source="aws.amazon.com/certification", url="https://aws.amazon.com/certification/"),
    ccarp=dict(questions="63", time="120 min", passing="720 of 1,000", source="Anthropic Partner Academy", url="https://anthropic-partners.skilljar.com/claude-certified-architect-professional-certification"),
    ccao=dict(questions="60", time="120 min", passing="720 of 1,000", source="Anthropic Partner Academy", url="https://anthropic-partners.skilljar.com/claude-certified-associate-foundations-certification"),
    ccdv=dict(questions="53", time="120 min", passing="720 of 1,000", source="Anthropic Partner Academy", url="https://anthropic-partners.skilljar.com/"),
    ccar=dict(questions="60", time="120 min", passing="720 of 1,000", source="Anthropic Partner Academy", url="https://anthropic-partners.skilljar.com/claude-certified-architect-foundations-certification"),
    ckad=dict(questions="15 to 20 tasks", time="120 min", passing="66%", source="training.linuxfoundation.org", url="https://training.linuxfoundation.org/certification/certified-kubernetes-application-developer-ckad/"),
    cka=dict(questions="15 to 20 tasks", time="120 min", passing="66%", source="training.linuxfoundation.org", url="https://training.linuxfoundation.org/certification/certified-kubernetes-administrator-cka/"),
    sy0801=dict(questions="Up to 90", time="90 min", passing="750 of 900", source="comptia.org", url="https://www.comptia.org/en-us/certifications/security/v8/"),
    tgp=dict(questions="8 scenario questions, ranked answers", time="90 min, open book", passing="24 of 40 points (60%)", source="opengroup.org", url="https://www.opengroup.org/certifications/togaf"),
    p2p=dict(questions="70 marks, scenario based", time="150 min, open book", passing="42 of 70 (60%)", source="peoplecert.org", url="https://www.peoplecert.org/browse-certifications/project-programme-and-portfolio-management/PRINCE2-2/PRINCE2-7-practitioner-3581"),
    prince2=dict(questions="60", time="60 min", passing="36 of 60 (60%)", source="peoplecert.org", url="https://www.peoplecert.org/browse-certifications/project-programme-and-portfolio-management"),
    dva=dict(questions="50 scored + 15 unscored", time="", passing="720 of 1,000", source="aws.amazon.com/certification", url="https://aws.amazon.com/certification/certified-developer-associate/"),
    pl300=dict(questions="See the exam page", time="100 min", passing="700 of 1,000", source="learn.microsoft.com", url="https://learn.microsoft.com/en-us/credentials/certifications/exams/pl-300/"),
    sc200=dict(questions="See the exam page", time="100 min", passing="700 of 1,000", source="learn.microsoft.com", url="https://learn.microsoft.com/en-us/credentials/certifications/exams/sc-200/"),
    az104=dict(questions="See the exam page", time="100 min", passing="700 of 1,000", source="learn.microsoft.com", url="https://learn.microsoft.com/en-us/credentials/certifications/exams/az-104/"),
    cissp=dict(questions="100 to 150 (adaptive)", time="3 hours", passing="700 of 1,000", source="isc2.org", url="https://www.isc2.org/certifications/cissp"),
    ai200=dict(questions="Not published", time="120 min", passing="700 of 1,000", source="learn.microsoft.com", url="https://learn.microsoft.com/en-us/credentials/certifications/exams/ai-200/"),
    ace=dict(questions="About 50 to 60", time="About 2 hours", passing="Not published", source="cloud.google.com", url="https://cloud.google.com/learn/certification/cloud-engineer"),
    psm1=dict(questions="80", time="60 minutes", passing="85 percent", source="scrum.org", url="https://www.scrum.org/professional-scrum-master-i-certification"),
    pspo=dict(questions="80", time="60 minutes", passing="85 percent", source="scrum.org", url="https://www.scrum.org/professional-scrum-product-owner-i-certification"),
    cism=dict(questions="150", time="See the exam page", passing="See the exam page", source="isaca.org", url="https://www.isaca.org/credentialing/cism"),
    sc500=dict(questions="See the exam page", time="120 min", passing="700 of 1,000", source="learn.microsoft.com", url="https://learn.microsoft.com/en-us/credentials/certifications/cloud-and-ai-security-engineer-associate/"),
    cimp=dict(questions="100", time="See the exam page", passing="70 correct (70%)", source="identitymanagementinstitute.org", url="https://identitymanagementinstitute.org/cimp-program-overview/"),
    cpmai=dict(questions="120 (100 scored)", time="160 min", passing="Not published", source="pmi.org", url="https://www.pmi.org/certifications"),
    aplus=dict(questions="Up to 90 per exam", time="90 min per exam", passing="675 (Core 1) and 700 (Core 2) of 900", source="comptia.org", url="https://www.comptia.org/en-us/certifications/a/"),
    netplus=dict(questions="Up to 90", time="90 min", passing="720 of 900", source="comptia.org", url="https://www.comptia.org/en-us/certifications/network/"),
    itil=dict(questions="40", time="60 min", passing="26 of 40 (65%)", source="peoplecert.org", url="https://www.peoplecert.org/browse-certifications/it-governance-and-service-management/ITIL-1/itil-5-foundation-version-50-4154"),
    sc900=dict(questions="See the exam page", time="45 min", passing="700 of 1,000", source="learn.microsoft.com", url="https://learn.microsoft.com/en-us/credentials/certifications/exams/sc-900/"),
    ai901=dict(questions="See the exam page", time="See the exam page", passing="700 of 1,000", source="learn.microsoft.com", url="https://learn.microsoft.com/en-us/credentials/certifications/exams/ai-901/"),
    az900=dict(questions="See the exam page", time="45 min", passing="700 of 1,000", source="learn.microsoft.com", url="https://learn.microsoft.com/en-us/credentials/certifications/azure-fundamentals/"),
    cc=dict(questions="100 to 125 (adaptive)", time="120 min", passing="700 of 1,000", source="isc2.org", url="https://www.isc2.org/certifications/cc"),
    cdl=dict(questions="50 to 60", time="90 min", passing="Not published", source="cloud.google.com", url="https://cloud.google.com/learn/certification/cloud-digital-leader"),
    tf=dict(questions="Not published", time="60 min", passing="Not published", source="developer.hashicorp.com", url="https://developer.hashicorp.com/certifications/terraform-associate"),
    kcna=dict(questions="60", time="90 min", passing="75%", source="training.linuxfoundation.org", url="https://training.linuxfoundation.org/certification/kubernetes-cloud-native-associate/"),
)


def slugify(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower().replace("&", " and ")).strip("-")
    return s


def plain(s):
    s = re.sub(r"\*\*\[.*?\]\*\*", "", s)
    s = re.sub(r"[*_`]+", "", s)
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------------------------------------------- modules and transcripts
def parse_slides(path):
    """({slide number: part}, [(part, title)], {slide number: title})"""
    part, parts, slide_part, titles = 1, [], {}, {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"<!--\s*PART\s+(\d+)\s*:?\s*(.*?)\s*-->", line)
        if m:
            part = int(m.group(1))
            parts.append((part, m.group(2)))
            continue
        m = re.match(r"##\s+SLIDE\s+(\d+):\s*(.+)$", line)
        if m:
            slide_part[int(m.group(1))] = part
            titles[int(m.group(1))] = plain(m.group(2))
    if not parts:
        parts = [(1, "")]
    return slide_part, parts, titles


def parse_scripts(path):
    t = path.read_text(encoding="utf-8")
    first = t.splitlines()[0]
    m = re.match(r"#\s*Module\s+\d+:\s*(.+?)\s*[—-]+\s*Speaker Scripts", first)
    title = m.group(1) if m else None
    chunks = re.split(r"^###\s+Script\s*[—-]\s*Slide\s+(\d+):\s*(.+)$", t, flags=re.M)
    out = {}
    for i in range(1, len(chunks), 3):
        body = chunks[i + 2]
        body = re.sub(r"\*\(~[^)]*\)\*", "", body)
        body = re.sub(r"\[PAUSE[^\]]*\]", "", body)
        body = body.split("\n---")[0]
        text = " ".join(plain(x) for x in body.strip().split("\n\n") if x.strip())
        out[int(chunks[i])] = dict(title=plain(chunks[i + 1]), text=text)
    return title, out


def small_image(src, dest, size=(480, 270)):
    dest.parent.mkdir(parents=True, exist_ok=True)
    Image.open(src).convert("RGB").resize(size, Image.LANCZOS).save(dest, "JPEG", quality=78, optimize=True)


def cdmp_thumb(num):
    d = OC / "CDMP" / "Youtube-thumbnails"
    n = lambda f: int(re.search(r"\((\d+)\)", f.name).group(1))
    fs = sorted(d.glob("ChatGPT Image Jun 21, 2026, 01_02_*.png"), key=n) + sorted(d.glob("ChatGPT Image Jun 21, 2026, 01_06_*.png"), key=n)
    return fs[int(num)]


def build_pending_course(slug, c):
    """A course whose study notes are published before its videos: no modules, no playlist, a cover only."""
    folder = OC / c["folder"]
    cover = f"img/covers/{slug}.jpg"
    src = folder / "thumbnails" / "covers" / f"{c['folder']}-cover.png"
    (PUB / cover).parent.mkdir(parents=True, exist_ok=True)
    Image.open(src).convert("RGB").resize((960, 540), Image.LANCZOS).save(PUB / cover, "JPEG", quality=82, optimize=True)
    return dict(kind="certification", topic=None, slug=slug, institute=c["institute"], short=c["short"], name=c["name"], title=c["title"], accent=c["accent"], desc=c["desc"], audience=c["audience"],
                sources=c["sources"], playlist="", pending=True, cover=cover, modules=[], facts=FACTS.get(slug), videos=0, seconds=0), []


def build_course(slug, c):
    folder = OC / c["folder"]
    prog = json.loads((folder / "upload_progress.json").read_text(encoding="utf-8"))
    vids = {k: v["id"] for k, v in prog["videos"].items()} if "videos" in prog else dict(prog["uploaded"])
    modules, warns = [], []
    for mdir in sorted(p for p in folder.iterdir() if p.is_dir() and re.match(r"\d\d-", p.name)):
        num = mdir.name[:2]
        if not (mdir / "scripts.md").exists() or not (mdir / "slides.md").exists():
            warns.append(f"{slug} {mdir.name}: no scripts.md or slides.md")
            continue
        title, scripts = parse_scripts(mdir / "scripts.md")
        slide_part, parts_meta, slide_titles = parse_slides(mdir / "slides.md")
        title = title or mdir.name[3:].replace("-", " ")
        mslug = f"{num}-{slugify(title)}"
        parts, transcripts = [], {}
        for pn, ptitle in parts_meta:
            key = f"{mdir.name}-part-{pn}"
            vid = vids.get(key) or (vids.get(mdir.name) if pn == 1 else None)
            if not vid:
                warns.append(f"{slug} {key}: no video id")
                continue
            ym = YT.get(vid, {})
            sections = [dict(title=scripts[n]["title"], text=scripts[n]["text"]) for n in sorted(scripts) if slide_part.get(n, 1) == pn and scripts[n]["text"]]
            chapters = ym.get("chapters") or []
            if chapters and len(chapters) == len(sections):                       # one chapter per slide: the transcript gets its time stamps
                for s, ch in zip(sections, chapters):
                    s["at"] = ch[0]
            thumb = None
            src = cdmp_thumb(num) if slug == "cdmp" else folder / "thumbnails" / "3d" / f"{key}.png"
            if slug in ("togaf", "aigov"):                                       # the images that are on the YouTube videos (fetched once into public/img/modules)
                if (PUB / f"img/modules/{slug}/{num}-{pn}.jpg").exists():
                    thumb = f"img/modules/{slug}/{num}-{pn}.jpg"
            elif src.exists():
                thumb = f"img/modules/{slug}/{num}-{pn}.jpg"
                small_image(src, PUB / thumb)
            parts.append(dict(part=pn, id=vid, title=ptitle or title, seconds=ym.get("seconds"), chapters=chapters, published=ym.get("published"), thumb=thumb))
            transcripts[str(pn)] = sections
        if not parts:
            continue
        deck = mdir / f"{mdir.name}.pptx"
        dl = None
        if deck.exists():
            dl = f"downloads/{slug}/{mslug}.pptx"
            (PUB / dl).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(deck, PUB / dl)
        out = DATA / "transcripts" / slug / f"{num}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(transcripts, ensure_ascii=False), encoding="utf-8")
        modules.append(dict(num=num, slug=mslug, title=title, desc=parts[0]["title"], parts=parts, deck=dl, deck_kb=round(deck.stat().st_size / 1024) if deck.exists() else None,
                            seconds=sum(p["seconds"] or 0 for p in parts), words=sum(len(s["text"].split()) for p in transcripts.values() for s in p)))
    cover = f"img/covers/{slug}.jpg"
    src = OC / "CDMP" / "Youtube-thumbnails" / "ChatGPT Image Jun 21, 2026, 01_03_53 AM.png" if slug == "cdmp" else folder / "thumbnails" / "covers" / f"{c['folder']}-cover.png"
    (PUB / cover).parent.mkdir(parents=True, exist_ok=True)
    Image.open(src).convert("RGB").resize((960, 540), Image.LANCZOS).save(PUB / cover, "JPEG", quality=82, optimize=True)
    course = dict(kind=c.get("kind", "certification"), topic=c.get("topic"), slug=slug, institute=c["institute"], short=c["short"], name=c["name"], title=c["title"], accent=c["accent"], desc=c["desc"], audience=c["audience"],
                  sources=c["sources"], playlist=prog["playlist_id"], cover=cover, modules=modules, facts=FACTS.get(slug),
                  videos=sum(len(m["parts"]) for m in modules), seconds=sum(m["seconds"] for m in modules))
    return course, warns


# ---------------------------------------------------------------------------------------------------- study notes
# The Specialist study plans were written for one candidate, so their personal parts are taken out before anything is published (the name, score, strengths and gaps,
# the weekly schedule with its personal tasks, the changelog). The rules that find those parts name the personal details themselves, so they live in
# tools/_private/plan_scrub.py, which is git-ignored and never published. Every removal is listed in tools/_private/scrub_report.md. Without that file the
# Specialist notes are skipped.
try:
    from _private.plan_scrub import PLAN_SCRUB as _PLAN_SCRUB
except ImportError:
    _PLAN_SCRUB = None
SPECIALIST = [
    dict(path=REPO / "DAMA" / "CDMP-Practitioner" / "data-governance" / "DG_Specialist_Study_Plan.md", num="15", title="Data Governance and Stewardship Specialist: Reference Notes",
         group="Specialist exam notes", label="Specialist", short="Spec", modules=["03"], header="bold", drop_header=True, scrub=_PLAN_SCRUB),
    dict(path=REPO / "DAMA" / "CDMP-Practitioner" / "master-data-management" / "MDM_Specialist_Study_Plan.md", num="16", title="Reference and Master Data Specialist: Reference Notes",
         group="Specialist exam notes", label="Specialist", short="Spec", modules=["10"], header="bold", drop_header=True, scrub=_PLAN_SCRUB),
]
if not _PLAN_SCRUB:
    print("tools/_private/plan_scrub.py not found: the Specialist notes are skipped")
    SPECIALIST = []
NOTES = {
    "csm": dict(root=REPO / "CSM" / "markdown", glob="Topic_*.md", qa=True),
    "pmp": dict(root=REPO / "PMP" / "markdown", glob="Topic_*.md", qa=True, plan=OC / "PMP" / "COURSE_PLAN.md"),
    "cdmp": dict(root=REPO / "DAMA" / "CDMP-Associate" / "markdown", glob="Chapter_*.md", qa=False, kind="Chapter", extras=SPECIALIST),
    # KCNA: generated from the verified course slides by OnlineCourses\KCNA\make_study_notes.py (one note per module); the group is the exam domain of the module
    "kcna": dict(root=OC / "KCNA" / "study-notes", glob="Module_*.md", qa=True, kind="Module", link_word="Module", group_from="Curriculum",
                 group_default={"00": "Start here", "15": "Review and exam day", "16": "Review and exam day"}),
    # CKA: the study notes of the course (OnlineCourses\CNCF-CKA\study-notes, one note per module, with lab tasks and recall questions); grouped by exam domain
    "cka": dict(root=OC / "CNCF-CKA" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                groups=[("Start here", {"00"}), ("Cluster Architecture, Installation and Configuration (25%)", {"01", "02", "03", "04"}), ("Workloads and Scheduling (15%)", {"05", "06"}),
                        ("Services and Networking (20%)", {"07", "08", "09"}), ("Storage (10%)", {"10"}), ("Troubleshooting (30%)", {"11", "12", "13"}),
                        ("Review and exam day", {"14", "15", "16"})]),
    # ISC2 CC, Cloud Digital Leader and Terraform Associate: the study notes of the courses (one note per module, with exam questions and recall questions); grouped by exam domain
    "cc": dict(root=OC / "ISC2-CC" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
               groups=[("Start here", {"00"}), ("Security Principles (24%)", {"01", "02", "03", "04"}), ("Security Governance (17.3%)", {"05", "06"}),
                       ("Identity and Access Management Concepts (20%)", {"07", "08"}), ("Networking and Cloud Security Concepts (21.3%)", {"09", "10", "11", "12"}),
                       ("Security Operations and Incident Response (17.3%)", {"13", "14", "15", "16", "17"}), ("Review and exam day", {"18"})]),
    "cdl": dict(root=OC / "GCP-CDL" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                groups=[("Start here", {"00"}), ("Digital transformation (about 18%)", {"01", "02"}), ("Exploring data transformation (about 18%)", {"03", "04", "05"}),
                        ("Innovating with AI (about 18%)", {"06", "07"}), ("Modernize infrastructure and applications (about 18%)", {"08", "09"}),
                        ("Trust and security (about 18%)", {"10", "11"}), ("Scaling with operations (about 10%)", {"12", "13"}), ("Review and exam day", {"14"})]),
    "tf": dict(root=OC / "Terraform-Associate" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
               groups=[("Start here", {"00"}), ("1. Infrastructure as Code", {"01"}), ("2. Terraform fundamentals", {"02", "03"}), ("3. Core workflow", {"04"}),
                       ("4. Configuration", {"05", "06", "07", "08", "09", "10"}), ("5. Modules", {"11", "12"}), ("6. State management", {"13", "14"}),
                       ("7. Maintain infrastructure", {"15"}), ("8. HCP Terraform", {"16"}), ("Review and exam day", {"17"})]),
    # CKAD: the study notes of the course (OnlineCourses\CNCF-CKAD\study-notes, one note per module, with lab tasks and recall questions); grouped by exam domain
    "ckad": dict(root=OC / "CNCF-CKAD" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                 groups=[("Start here", {"00"}), ("Application Design and Build (20%)", {"01", "02", "03", "04"}), ("Application Deployment (20%)", {"05", "06"}),
                         ("Application Observability and Maintenance (15%)", {"07", "08"}), ("Application Environment, Configuration and Security (25%)", {"09", "10", "11", "12", "13"}),
                         ("Services and Networking (20%)", {"14", "15", "16"}), ("Review and exam day", {"17", "18", "19"})]),
    # AZ-900: the study notes of the course (OnlineCourses\AZ-900\study-notes, one note per module, with exam-style questions and recall questions); grouped by skill area
    "az900": dict(root=OC / "AZ-900" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                  groups=[("Start here", {"00"}), ("Cloud concepts (25-30%)", {"01", "02", "03"}), ("Azure architecture and services (35-40%)", {"04", "05", "06", "07", "08", "09", "10"}),
                          ("Management and governance (30-35%)", {"11", "12", "13", "14"}), ("Review and exam day", {"15"})]),
    # PRINCE2 7 Foundation: the study notes of the course (OnlineCourses\PRINCE2-Foundation\study-notes); grouped by syllabus learning outcome
    "prince2": dict(root=OC / "PRINCE2-Foundation" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                    groups=[("Start here", {"00"}), ("Key concepts and the principles (11%)", {"01", "02"}), ("The people element (14%)", {"03", "04"}),
                            ("The practices (60%)", {"05", "06", "07", "08", "09", "10", "11", "14"}), ("The processes (15%)", {"12", "13"}), ("Review and exam day", {"15"})]),
    # PRINCE2 7 Practitioner: the study notes of the course (OnlineCourses\PRINCE2-Practitioner\study-notes); grouped by learning outcome
    "p2p": dict(root=OC / "PRINCE2-Practitioner" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                groups=[("Start here", {"00"}), ("The principles in context (10%)", {"01"}), ("People management (9%)", {"02"}),
                        ("The practices in context (51%)", {"03", "04", "05", "06", "07", "08", "09"}), ("The processes in context (30%)", {"10", "11", "12", "13", "14", "15", "16"}),
                        ("Review and exam day", {"17"})]),
    # TOGAF 10 Practitioner: the study notes of the course (OnlineCourses\TOGAF-Practitioner\study-notes); grouped by syllabus unit
    "tgp": dict(root=OC / "TOGAF-Practitioner" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                groups=[("Start here", {"00"}), ("The foundation the scenarios assume", {"01"}), ("Unit 1: Context for enterprise architecture", {"02", "03"}), ("Unit 2: Stakeholder management", {"04"}),
                        ("Unit 3: Phase A", {"05"}), ("Unit 4: Developing the architecture (Phases B, C and D)", {"06", "07", "08"}), ("Unit 5: Implementing the architecture (Phases E, F and G)", {"09", "10", "11"}),
                        ("Unit 6: Phase H", {"12"}), ("Unit 7: Requirements management", {"13"}), ("Unit 8: Supporting the ADM work", {"14", "15"}), ("Exam technique and practice", {"16", "17"})]),
    # Git and GitHub for Teams: the study notes of the course (OnlineCourses\Git-GitHub\study-notes, one note per module, with practice questions and recall questions); grouped by part
    "git": dict(root=OC / "Git-GitHub" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                groups=[("Part 1: Foundations", {"00", "01", "02"}), ("Part 2: Branching and history", {"03", "04", "05", "06"}), ("Part 3: Working with remotes", {"07"}),
                        ("Part 4: GitHub collaboration", {"08", "09", "10", "11", "12"}), ("Part 5: Automation and safety", {"13", "14", "15"}), ("Part 6: Practice", {"16"})]),
    # DVA-C03: the study notes of the course (OnlineCourses\AWS-DVA\study-notes); grouped by exam domain
    "dva": dict(root=OC / "AWS-DVA" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                groups=[("Start here", {"00"}), ("Development with AWS Services (30%)", {"01", "02", "03", "04", "05", "06", "07"}), ("Security (26%)", {"08", "09", "10"}),
                        ("Testing and Deployment (22%)", {"11", "12", "13"}), ("Troubleshooting and Optimization (22%)", {"14", "15"}), ("Review and exam day", {"16"})]),
    # AZ-104: the study notes of the course (OnlineCourses\AZ-104\study-notes); grouped by skill area
    # SC-200: the study notes of the course (OnlineCourses\SC-200\study-notes, one note per module, with exam questions and recall questions); grouped by exam domain
    # PL-300: the study notes of the course (OnlineCourses\PL-300\study-notes, one note per module, with exam questions and recall questions); grouped by exam domain
    "pl300": dict(root=OC / "PL-300" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                  groups=[("Start here", {"00"}), ("Prepare the data (25-30%)", {"01", "02", "03", "04"}), ("Model the data (25-30%)", {"05", "06", "07", "08"}),
                          ("Visualize and analyze the data (25-30%)", {"09", "10", "11", "12", "13"}), ("Manage and secure Power BI (15-20%)", {"14", "15"}), ("Review and exam day", {"16"})]),
    "sc200": dict(root=OC / "SC-200" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                  groups=[("Start here", {"00"}), ("Manage a security operations environment (40-45%)", {"01", "02", "03", "04", "05", "06", "07", "08", "09", "10"}),
                          ("Respond to security incidents (35-40%)", {"11", "12", "13", "14", "15"}), ("Perform threat hunting (20-25%)", {"16", "17", "18"}), ("Review and exam day", {"19"})]),
    "az104": dict(root=OC / "AZ-104" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                  groups=[("Start here", {"00"}), ("Manage Azure identities and governance (20-25%)", {"01", "02", "03"}), ("Implement and manage storage (15-20%)", {"04", "05", "06"}),
                          ("Deploy and manage compute resources (20-25%)", {"07", "08", "09", "10", "11"}), ("Implement and manage virtual networking (15-20%)", {"12", "13", "14"}),
                          ("Monitor and maintain Azure resources (10-15%)", {"15", "16"}), ("Review and exam day", {"17"})]),
    # Network+ N10-009: the study notes of the course (OnlineCourses\NetworkPlus\study-notes); grouped by exam domain
    "netplus": dict(root=OC / "NetworkPlus" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                    groups=[("Start here", {"00"}), ("Networking concepts (23%)", {"01", "02", "03", "04", "05", "06", "07"}), ("Network implementation (20%)", {"08", "09", "10", "11"}),
                            ("Network operations (19%)", {"12", "13", "14", "15", "16"}), ("Network security (14%)", {"17", "18", "19"}), ("Network troubleshooting (24%)", {"20", "21", "22", "23", "24"}),
                            ("Review and exam day", {"25"})]),
    # A+ 220-1201 and 220-1202: the study notes of the course (OnlineCourses\APlus\study-notes); grouped by exam and domain
    "cissp": dict(root=OC / "CISSP" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                  groups=[("Start here", {"00"}), ("Domain 1: Security and Risk Management", {"01", "02", "03", "04", "05", "06"}), ("Domain 2: Asset Security", {"07", "08"}),
                          ("Domain 3: Security Architecture and Engineering", {"09", "10", "11", "12", "13"}), ("Domain 4: Communication and Network Security", {"14", "15", "16"}),
                          ("Domain 5: Identity and Access Management", {"17", "18", "19"}), ("Domain 6: Security Assessment and Testing", {"20", "21"}),
                          ("Domain 7: Security Operations", {"22", "23", "24", "25", "26", "27"}), ("Domain 8: Software Development Security", {"28", "29"}),
                          ("Review and practice exams", {"30", "31"})]),
    "ai200": dict(root=OC / "AI-200" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                  groups=[("Start here", {"00", "01"}), ("Domain 1: Develop containerized solutions", {"02", "03", "04", "05", "06", "07", "08"}),
                          ("Domain 2: Azure data management services", {"09", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19"}),
                          ("Domain 3: Connect to and consume Azure services", {"20", "21", "22", "23"}), ("Domain 4: Secure, monitor and troubleshoot", {"24", "25", "26", "27"}),
                          ("Review and practice", {"28", "29"})]),
    "ace": dict(root=OC / "GCP-ACE" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                groups=[("Start here", {"00"}), ("Section 1: Setting up a cloud solution environment (20%)", {"01", "02", "03"}),
                        ("Section 2: Planning and implementing a cloud solution (30%)", {"%02d" % i for i in range(4, 17)}),
                        ("Section 3: Ensuring the successful operation of a cloud solution (30%)", {"%02d" % i for i in range(17, 25)}),
                        ("Section 4: Configuring access and security (20%)", {"25", "26"}), ("Review and practice", {"27", "28"})]),
    "psm1": dict(root=OC / "PSM-I" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                 groups=[("Start here", {"00"}), ("Focus Area 1: Understanding and applying the Scrum framework", {"%02d" % i for i in list(range(1, 11)) + [12, 13]}),
                         ("Focus Area 1 and 3: Product Backlog and its management", {"11"}), ("Focus Area 3: Managing products with agility", {"14", "15"}),
                         ("Focus Area 2: Developing people and teams", {"16", "17"}), ("Review and practice", {"18", "19"})]),
    "pspo": dict(root=OC / "PSPO-I" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                 groups=[("Start here", {"00"}), ("Focus Area 1: Understanding and applying the Scrum framework", {"01", "02", "03", "04"}),
                         ("Focus Area 3: Managing products with agility", {"%02d" % i for i in range(5, 14)}),
                         ("Focus Area 1: The Sprint and the Increment", {"14", "15", "17"}), ("Focus Area 2: Developing people and teams", {"16"}), ("Review and practice", {"18", "19"})]),
    "cism": dict(root=OC / "ISACA-CISM" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                 groups=[("Start here", {"00"}), ("Domain 1: Information Security Governance (18%)", {"01", "02", "03"}), ("Domain 2: Information Security Risk Management (20%)", {"04", "05", "06"}),
                         ("Domain 3: Information Security Program (33%)", {"%02d" % i for i in range(7, 17)}), ("Domain 4: Incident Management (29%)", {"%02d" % i for i in range(17, 23)}),
                         ("Review and practice exams", {"23", "24"})]),
    "sc500": dict(root=OC / "SC-500" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                  groups=[("Start here", {"00"}), ("Section 1: Manage identity, access, and governance (20-25%)", {"%02d" % i for i in range(1, 7)}),
                          ("Section 2: Secure storage, databases, and networking (25-30%)", {"%02d" % i for i in range(7, 12)}), ("Section 3: Secure compute (20-25%)", {"%02d" % i for i in range(12, 20)}),
                          ("Section 4: Manage and monitor security posture (20-25%)", {"%02d" % i for i in range(20, 25)}), ("Review and practice questions", {"25", "26"})]),
    "cimp": dict(root=OC / "IMI-CIMP" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                 groups=[("Start here", {"00", "01"}), ("CRD 1: Threat Management", {"02", "03", "04"}), ("CRD 2: Project Management", {"05", "06"}),
                         ("CRD 3: Product Selection and Implementation", {"07", "08"}), ("CRD 4: Software Security", {"09", "10"}), ("CRD 5: Cloud Security", {"11", "12"}),
                         ("CRD 6: IAM Architecture, Protocols and Standards", {"13", "14"}), ("CRD 7: IoT and API Security", {"15", "16"}), ("CRD 8: Artificial Intelligence and Machine Learning", {"17"}),
                         ("CRD 9: Compliance Assurance", {"18"}), ("CRD 10: Digital Identity Guidelines", {"19", "20"}), ("Review and practice exams", {"21", "22"})]),
    "cpmai": dict(root=OC / "PMI-CPMAI" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                  groups=[("Start here", {"00", "01"}), ("Domain II: Identify Business Needs and Solutions (26%)", {"02", "03", "04", "05", "06"}), ("Domain III: Identify Data Needs (26%)", {"07", "08", "09", "10"}),
                          ("Domain IV: Manage AI Model Development and Evaluation (16%)", {"11", "12", "13"}), ("Domain V: Operationalize AI Solution (17%)", {"14", "15", "16"}),
                          ("Domain I: Support Responsible and Trustworthy AI Efforts (15%)", {"17", "18", "19"}), ("Review and practice exams", {"20", "21"})]),
    "aplus": dict(root=OC / "APlus" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                  groups=[("Start here", {"00"}), ("Core 1: Mobile devices (13%)", {"01", "02"}), ("Core 1: Networking (23%)", {"03", "04", "05", "06"}),
                          ("Core 1: Hardware (25%)", {"07", "08", "09", "10"}), ("Core 1: Virtualization and cloud computing (11%)", {"11"}),
                          ("Core 1: Hardware and network troubleshooting (28%)", {"12", "13", "14"}), ("Core 1: Review and practice exam", {"15"}),
                          ("Core 2: Operating systems (28%)", {"16", "17", "18", "19", "20", "21"}), ("Core 2: Security (28%)", {"22", "23", "24", "25"}),
                          ("Core 2: Software troubleshooting (23%)", {"26", "27"}), ("Core 2: Operational procedures (21%)", {"28", "29", "30", "31"}),
                          ("Core 2: Review and practice exam", {"32"})]),
    # ITIL Foundation (Version 5): the study notes of the course (OnlineCourses\ITIL-Foundation\study-notes); grouped by syllabus category
    "itil": dict(root=OC / "ITIL-Foundation" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                 groups=[("Start here", {"00"}), ("Key ITIL terms and definitions (30%)", {"01", "02", "03"}), ("The four dimensions (10%)", {"04"}),
                         ("The Product and Service Lifecycle (10%)", {"05", "06", "07"}), ("The ITIL Value System (40%)", {"08", "09", "10", "11"}),
                         ("Value streams, AI and other frameworks (10%)", {"12", "13", "14"}), ("Review and exam day", {"15"})]),
    # SC-900: the study notes of the course (OnlineCourses\SC-900\study-notes); grouped by skill area
    "sc900": dict(root=OC / "SC-900" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                  groups=[("Start here", {"00"}), ("Security, compliance and identity concepts (10-15%)", {"01", "02"}), ("Microsoft Entra (25-30%)", {"03", "04", "05", "06"}),
                          ("Microsoft security solutions (35-40%)", {"07", "08", "09", "10"}), ("Microsoft compliance solutions (20-25%)", {"11", "12", "13", "14"}), ("Review and exam day", {"15"})]),
    # AI-901: the study notes of the course (OnlineCourses\AI-901\study-notes, one note per module, with exam-style questions and recall questions); grouped by skill area
    "ai901": dict(root=OC / "AI-901" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                  groups=[("Start here", {"00"}), ("Identify AI concepts and capabilities (40-45%)", {"01", "02", "03", "04", "05"}),
                          ("Implement AI solutions by using Microsoft Foundry (55-60%)", {"06", "07", "08", "09", "10", "11", "12"}), ("Review and exam day", {"13"})]),
    # Security+ SY0-801: the study notes of the course (OnlineCourses\Security-SY0-801\study-notes); grouped by exam domain
    "sy0801": dict(root=OC / "Security-SY0-801" / "study-notes", glob="Module_*.md", qa=True, header="bold", kind="Module", link_word="Module",
                   groups=[("Start here", {"00"}), ("General Security Concepts (16%)", {"01", "02", "03"}), ("Threats, Vulnerabilities, and Attacks (24%)", {"04", "05", "06", "07", "08"}),
                           ("Security Architecture (19%)", {"09", "10", "11"}), ("Security Operations (27%)", {"12", "13", "14", "15", "16", "17"}),
                           ("Security Program Management and Oversight (14%)", {"18", "19", "20"}), ("Review and exam day", {"21"})]),
    # AIGP: generated from the verified course slides by OnlineCourses\AIGP\make_study_notes.py (one note per module); the group is the domain of the Body of Knowledge
    "aigp": dict(root=OC / "AIGP" / "study-notes", glob="Module_*.md", qa=True, kind="Module", link_word="Module", group_from="Domain",
                 group_default={"00": "Start here", "14": "Review and exam day", "15": "Review and exam day"}),
    # CLF: generated from the verified course slides by OnlineCourses\make_aws_study_notes.py (one note per module); the group is the exam domain
    "clf": dict(root=OC / "AWS-CLF" / "study-notes", glob="Module_*.md", qa=True, kind="Module", link_word="Module", group_from="Exam guide", group_full=True,
                 group_default={"00": "Start here", "15": "Review and exam day", "16": "Review and exam day"}),
    # AIF: generated from the verified course slides by OnlineCourses\make_aws_study_notes.py (one note per module); the group is the exam domain
    "aif": dict(root=OC / "AWS-AIF" / "study-notes", glob="Module_*.md", qa=True, kind="Module", link_word="Module", group_from="Exam guide", group_full=True,
                 group_default={"00": "Start here", "15": "Review and exam day", "16": "Review and exam day"}),
    # SAA: generated from the verified course slides by OnlineCourses\make_aws_study_notes.py (one note per module); the group is the exam domain
    "saa": dict(root=OC / "AWS-SAA" / "study-notes", glob="Module_*.md", qa=True, kind="Module", link_word="Module", group_from="Exam guide", group_full=True,
                 group_default={"00": "Start here", "15": "Review and exam day", "16": "Review and exam day"}),
    # DEA: the study notes of the course (OnlineCourses\AWS-DEA\study-notes, one note per module); the group is the exam domain
    "dea": dict(root=OC / "AWS-DEA" / "study-notes", glob="Module_*.md", qa=True, kind="Module", link_word="Module", group_from="Exam guide", group_full=True,
                 group_default={"00": "Start here", "19": "Review and exam day", "20": "Review and exam day"}),
    # CCAR-F: the study notes of the course (OnlineCourses\Anthropic-CCAR-F\study-notes, one note per module); the group is the exam domain
    "ccar": dict(root=OC / "Anthropic-CCAR-F" / "study-notes", glob="Module_*.md", qa=True, kind="Module", link_word="Module", group_from="Exam guide", group_full=True,
                 group_default={"00": "Start here", "15": "Review and exam day", "16": "Review and exam day", "17": "Review and exam day"}),
    "ccdv": dict(root=OC / "Anthropic-CCDV-F" / "study-notes", glob="Module_*.md", qa=True, kind="Module", link_word="Module", group_from="Exam guide", group_full=True,
                 group_default={"00": "Start here", "17": "Review and exam day", "18": "Review and exam day"}),
    "ccao": dict(root=OC / "Anthropic-CCAO-F" / "study-notes", glob="Module_*.md", qa=True, kind="Module", link_word="Module", group_from="Exam guide", group_full=True,
                 group_default={"00": "Start here", "17": "Review and exam day", "18": "Review and exam day"}),
    "ccarp": dict(root=OC / "Anthropic-CCAR-P" / "study-notes", glob="Module_*.md", qa=True, kind="Module", link_word="Module", group_from="Exam guide", group_full=True,
                  group_default={"00": "Start here", "18": "Review and exam day", "19": "Review and exam day"}),
    "togaf": dict(root=REPO / "TOGAF", glob="week*/Week_*.md", qa=False, header="bold", kind="Week",
                  scrub=dict(drop_lines=[r"\d+\. \*\*Apply to your experience\.\*\*"]),      # one prompt in Week 1 is about the author's own work history
                  append={"01": (REPO / "TOGAF" / "week1" / "Quick_Reference_Week_1.md", "Quick Reference Card for Week 1")},
                  groups=[("Learn the framework (Weeks 1 to 4)", {"01", "02", "03", "04"}), ("Apply it (Weeks 5 and 6)", {"05", "06"}), ("Practice and exam day (Weeks 7 and 8)", {"07", "08"})],
                  # which video modules each weekly guide goes with: an editorial choice for navigation, by topic
                  modules_of={"01": (["01", "02"], ""), "02": (["03", "04", "05"], ""), "03": (["06", "05", "12", "09"], ""), "04": (["08", "13", "10", "09"], ""),
                              "05": (["04"], ""), "06": (["07", "11", "14"], ""), "07": (["14"], ""), "08": (["14"], "")}),
}


# ---------------------------------------------------------------------------------------------------- glossaries
CSM_TERMS = [   # (term, module, the Scrum Guide's own sentence); every sentence is checked against the Guide text
    ("Scrum", "01", "Scrum is a lightweight framework that helps people, teams and organizations generate value through adaptive solutions for complex problems."),
    ("Empiricism", "01", "Empiricism asserts that knowledge comes from experience and making decisions based on what is observed."),
    ("Scrum Team", "03", "The Scrum Team consists of one Scrum Master, one Product Owner, and Developers."),
    ("Product Owner", "04", "The Product Owner is accountable for maximizing the value of the product resulting from the work of the Scrum Team."),
    ("Scrum Master", "05", "The Scrum Master is accountable for establishing Scrum as defined in the Scrum Guide."),
    ("Sprint", "06", "Sprints are the heartbeat of Scrum, where ideas are turned into value."),
    ("Sprint Planning", "07", "Sprint Planning initiates the Sprint by laying out the work to be performed for the Sprint."),
    ("Daily Scrum", "08", "The purpose of the Daily Scrum is to inspect progress toward the Sprint Goal and adapt the Sprint Backlog as necessary, adjusting the upcoming planned work."),
    ("Sprint Review", "09", "The purpose of the Sprint Review is to inspect the outcome of the Sprint and determine future adaptations."),
    ("Sprint Retrospective", "09", "The purpose of the Sprint Retrospective is to plan ways to increase quality and effectiveness."),
    ("Product Backlog", "10", "The Product Backlog is an emergent, ordered list of what is needed to improve the product."),
    ("Product Goal", "10", "The Product Goal describes a future state of the product which can serve as a target for the Scrum Team to plan against."),
    ("Sprint Backlog", "11", "The Sprint Backlog is composed of the Sprint Goal (why), the set of Product Backlog items selected for the Sprint (what), as well as an actionable plan for delivering the Increment (how)."),
    ("Sprint Goal", "11", "The Sprint Goal is the single objective for the Sprint."),
    ("Increment", "12", "An Increment is a concrete stepping stone toward the Product Goal."),
    ("Definition of Done", "12", "The Definition of Done is a formal description of the state of the Increment when it meets the quality measures required for the product."),
]


def build_glossary(slug, mods):
    if slug == "csm":
        guide = re.sub(r"\s+", " ", (ROOT / "tools" / "_guide2020.txt").read_text(encoding="utf-8")).replace("’", "'").replace("“", '"').replace("”", '"')
        out = []
        for term, mod, sent in CSM_TERMS:
            if sent.replace("’", "'") not in guide:
                raise SystemExit(f"glossary sentence not in the Scrum Guide: {term}")
            out.append(dict(term=term, text=sent, module=mod, group="From the Scrum Guide"))
        return sorted(out, key=lambda x: x["term"].lower()), "Definitions are the Scrum Guide's own sentences. The Scrum Guide, by Ken Schwaber and Jeff Sutherland, is licensed under CC BY-SA 4.0."
    if slug == "kcna":
        t = (OC / "KCNA" / "15-Quick-Reference-Recap" / "glossary.md").read_text(encoding="utf-8")
        out, group = [], ""
        for ln in t.splitlines():
            if ln.startswith("## "):
                group = ln[3:].strip()
            m = re.match(r"\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(\d+(?:\s+and\s+\d+)*)\s*\|\s*$", ln)     # "2 and 6": the first module is the link
            if m and m.group(1) != "Term":
                out.append(dict(term=plain(m.group(1)), text=plain(m.group(2)), module=re.match(r"\d+", m.group(3)).group(0).zfill(2), group=group))
        return out, ""
    return None, ""


def main():
    site = dict(institutes=INSTITUTES, soon=SOON, courses=[])
    allwarn = []
    for slug, c in COURSES.items():
        if c.get("hold"):      # uploaded, but the YouTube step (titles, covers, readback) is not finished: not published yet
            print(f"{slug}: held back")
            continue
        if c.get("pending") and not (OC / c["folder"] / "upload_progress.json").exists():
            if not (OC / c["folder"] / "thumbnails" / "covers" / f"{c['folder']}-cover.png").exists() or not (NOTES[slug]["root"]).exists():
                print(f"{slug}: skipped (pending course without a cover or study notes yet)")
                continue
            course, warns = build_pending_course(slug, c)
            notes = build_notes(NOTES[slug], slug, c["institute"], [], DATA, PUB)
            course["notes"], course["glossary"] = notes, 0
            site["courses"].append(course)
            print(f"{slug}: PENDING videos, notes {len(notes) if notes else 0}")
            continue
        if not (OC / c["folder"] / "upload_progress.json").exists():
            print(f"{slug}: skipped (no uploaded videos yet)")
            continue
        try:    # a course whose upload is still running is not published: every part needs its video id and its place in the playlist
            prog = json.loads((OC / c["folder"] / "upload_progress.json").read_text(encoding="utf-8"))
            if "videos" in prog:
                expected = sum(len(re.findall(r"<!--\s*PART\s+\d+", (d / "slides.md").read_text(encoding="utf-8")))
                               for d in (OC / c["folder"]).iterdir() if d.is_dir() and re.match(r"\d\d-", d.name) and (d / "slides.md").exists())
                done = sum(1 for v in prog["videos"].values() if v.get("id") and v.get("in_playlist"))
                if expected and done < expected:
                    print(f"{slug}: skipped (upload incomplete: {done} of {expected} videos)")
                    continue
        except (OSError, ValueError):
            pass
        course, warns = build_course(slug, c)
        allwarn += warns
        notes = build_notes(NOTES[slug], slug, c["institute"], course["modules"], DATA, PUB) if slug in NOTES else None
        course["notes"] = notes
        g, note = build_glossary(slug, course["modules"])
        if g:
            (DATA / "glossary").mkdir(parents=True, exist_ok=True)
            (DATA / "glossary" / f"{slug}.json").write_text(json.dumps(dict(terms=g, note=note), ensure_ascii=False), encoding="utf-8")
        course["glossary"] = len(g) if g else 0
        site["courses"].append(course)
        print(f"{slug}: {len(course['modules'])} modules, {course['videos']} videos, {course['seconds'] // 60} min, notes {len(notes) if notes else 0}, glossary {course['glossary']}")
    built = {c_["slug"] for c_ in site["courses"]}
    site["institutes"] = [dict(i_, certs=[x for x in i_["certs"] if x in built]) for i_ in INSTITUTES if i_.get("hidden") or any(x in built for x in i_["certs"])]
    (DATA / "site.json").write_text(json.dumps(site, ensure_ascii=False, indent=1), encoding="utf-8")
    priv = ROOT / "tools" / "_private"
    priv.mkdir(exist_ok=True)
    rep = ["# What was taken out of the personal study plans", "", "Private: this file is not published and is git-ignored.", ""]
    for slug_, num_, title_, lines_ in SCRUB_LOG:
        rep += [f"## {slug_} {num_}: {title_}", "", f"{len(lines_)} lines or phrases removed.", ""] + ["    " + x[:300] for x in lines_ if x.strip()] + [""]
    (priv / "scrub_report.md").write_text("\n".join(rep), encoding="utf-8")
    for w in allwarn:
        print("WARN", w)


if __name__ == "__main__":
    main()
