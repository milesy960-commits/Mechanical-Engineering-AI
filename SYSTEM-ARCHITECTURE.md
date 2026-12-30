# AI Mechanical Engineer System Architecture

目标是让 Codex 依托本仓库成为 AI 机械工程师。只要求 Codex 实现和验收。能力必须进入共享目录，记录环境、输入、命令、预期结果和证据，使 Codex 新会话可按文档复现。仅留在本地或专属目录不算完成。

- Architecture version: 1.0
- Status: target architecture and implementation contract
- Scope: long-term mechanical engineering work. The A6 reducer assignment is only the first validation project.

## 1. Mission
Build an AI-assisted mechanical engineering system that can understand requirements, retrieve authoritative knowledge, derive and verify calculations, create and inspect CAD models and drawings, run appropriate simulations, and produce traceable engineering deliverables.

This is not a reducer-only project and not merely a CAD macro collection. It must support a growing range of machines, mechanisms, components, materials, manufacturing processes, and engineering workflows.

## 2. System layers
| Layer | Responsibility | Main repository area |
|---|---|---|
| L0 Engineering sources | Textbooks, standards, handbooks, manufacturer catalogs, project requirements | 07-Mechanical-Knowledge |
| L1 Knowledge services | OCR, page-aware indexing, formula/table extraction, semantic retrieval, provenance | 07-Mechanical-Knowledge |
| L2 Engineering reasoning | Requirement decomposition, concept selection, assumptions, design decisions, risk analysis | 06-AI-Agents |
| L3 Calculation services | Unit-aware formulas, component sizing, strength/life checks, optimization | 03-Python and 07 knowledge data |
| L4 CAD/CAE adapters | SolidWorks, CAXA/AutoCAD, simulation tools through supported APIs/MCP | 01-SolidWorks, 02-CAD-CAXA, 04-MCP |
| L5 Workflow orchestration | Reusable skills, agents, task state, approvals, error recovery | 05-Codex-Skills, 06-AI-Agents |
| L6 Verification | Unit tests, benchmark examples, geometry checks, simulation review, engineering sign-off | 09-Testing |
| L7 Deliverables | Calculation reports, drawings, BOMs, models, revision packages | 08-Projects, 10-Documentation |

## 3. Engineering workflow
1. Intake: capture task, operating environment, loads, constraints, standards, interfaces, deliverables and acceptance criteria.
2. Clarify: identify missing or ambiguous inputs; never silently invent critical engineering data.
3. Source: retrieve applicable textbook, standard, handbook and manufacturer data; record edition, revision, page/table/figure and access date.
4. Concept: compare feasible mechanisms and layouts; document assumptions and trade-offs.
5. Calculate: use explicit units, traceable equations, applicable limits and assumption flags.
6. Design: generate parametric CAD models and drawings from controlled design parameters.
7. Verify: independently check calculations; inspect geometry, interference, fit, tolerances, motion and simulation results as applicable.
8. Review: require human engineering approval for safety-critical decisions and release.
9. Release: package native files, neutral exports, drawings, BOM, calculation records, revision and validation evidence.
10. Learn: capture defects, corrections, test cases and reusable engineering skills.

## 4. Cross-cutting data contracts
Every engineering datum should carry, where applicable: stable ID, description, value, unit, tolerance/range, coordinate/frame definition, source ID, edition/revision, page/table/figure, applicability conditions, verification status, project/revision and timestamp.

Every formula record should carry: formula ID, displayed equation, variable definitions and SI units, assumptions, applicability and limit states, source location, verification status, benchmark tests, and implementation function/version if coded.

Every CAD/CAE artifact should carry: project and part/assembly IDs, source parameter set, model revision, software/version, adapter version, rebuild/export status, validation evidence and known limitations.

## 5. Design principles
- Source-first: standards, task specifications and approved references take precedence over model memory.
- Traceability: no critical result without a path back to inputs, formula, source and software version.
- Unit safety: dimensional consistency is checked at interfaces.
- Separation of concerns: knowledge, calculations, CAD automation, orchestration and validation remain independently testable.
- Reproducibility: identical inputs and versions should reproduce the same result within declared tolerances.
- Human authority: AI proposes and checks; qualified engineers approve safety-critical designs and releases.
- Incremental scope: build reusable engineering capabilities, not one-off project scripts.

## 6. Initial technology environment
Known environment: Windows, SolidWorks 2023, CAXA, Git/GitHub, Python environment to be verified, Codex and MCP integration in progress. Do not assume unverified software/API is installed or operational.

## 7. First project vs. system scope
The A6 two-stage expanded straight-tooth cylindrical gear reducer is the first practical project and a regression benchmark. It must not constrain the knowledge taxonomy, calculation engine, CAD adapters or future project portfolio. New projects should be independent project records using the same workflow and quality gates.

## 8. Current maturity
The repository contains initial mechanical knowledge records, a limited set of gear formulas/tables, A6 input registration and a preliminary work-machine calculation script. This is an early prototype, not a production-ready engineering platform. Full-text retrieval, complete textbook extraction, broad calculation coverage, CAD/CAE integration and end-to-end validation remain future work.
