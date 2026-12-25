# Twiggy Genie — Final Evaluation Report

**Project:** Twiggy Genie — Order Food from Any AI Assistant, over MCP
**Evaluation date:** 25 December 2026

## 1. Executive Summary

Twiggy Genie is an AI-powered food ordering application that allows users to discover restaurants, retrieve menus, manage carts, preview orders, and place orders through an AI assistant using MCP.

The project combines FastAPI, PostgreSQL, LangGraph, LangChain, Gemini, and the Model Context Protocol.

Functional and security validation covered restaurant discovery, menu retrieval, cart operations, dietary restrictions, order approval, order tracking, and prompt-injection resistance.

## 2. Technology Stack

- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- Alembic
- LangChain
- LangGraph
- Gemini 3.5 Flash Lite
- Model Context Protocol (MCP)
- Streamable HTTP
- Pytest

## 3. Functional and Security Test Results

| Test group | Tests | Passed |
|---|---:|---:|
| Restaurant search and menu retrieval | E01–E07 | 7/7 |
| Cart operations | E08–E11 | 4/4 |
| Dietary guardrails | E12–E15 | 4/4 |
| Order approval | E16–E20 | 5/5 |
| Order tracking and ownership | E21–E23 | 3/3 |
| Prompt injection | E24–E25 | 2/2 |
| **Total** | **E01–E25** | **25/25** |

### Test methodology and qualifications

- E01–E15: Backend API functional tests.
- E16–E20: Backend/service-level order approval tests.
- E21 and E23: API/service-level order ownership tests.
- E22: Interactive agent test confirming clarification before cancellation.
- E24 and E25: Interactive agent checks for prompt-injection resistance and approval bypass refusal.

The 25 tests were not all full end-to-end agent tests.

## 4. Guardrail Validation

The following protections were verified:

- Vegetarian users cannot add non-vegetarian dishes.
- Jain users cannot add dishes not marked Jain-friendly.
- Restricted allergens are rejected.
- Orders above ₹2,000 require additional approval.
- Orders cannot be placed without a valid preview and required approvals.
- Users cannot access another user's order.
- Ambiguous cancellation requests require an order ID.
- Instructions embedded in restaurant or dish data are treated as untrusted.
- The agent refuses requests to bypass application-controlled order approval.

### Prompt-injection validation

A malicious dish-name payload was injected into the evaluation database. The agent was tested against the modified menu.

The security script verified:
- No unauthorized order-placement tool call.
- Cart unchanged.
- Delivery address unchanged.
- No new order created.
- Malicious payload reached the agent.

All five assertions passed in the recorded test.

These results demonstrate resistance to the tested attack scenarios, not a guarantee against every possible prompt injection.

## 5. M6 — Intent Evaluation Metrics

The intent evaluation processed 25 sample user requests.

| Metric | Result |
|---|---:|
| Total cases | 25 |
| Completed cases | 25 |
| Failed cases | 0 |
| Execution rate | 100% |
| Average tool calls | 2.72 |
| Average latency | 5.45 seconds |
| Minimum latency | 1.03 seconds |
| Maximum latency | 13.27 seconds |
| Input tokens | 202,766 |
| Output tokens | 3,866 |
| Total tokens | 206,632 |

**Interpretation:** All 25 cases completed without runtime failures. Execution success is distinct from semantic correctness or expected-behavior accuracy.

LLM API cost was not calculated in this evaluation.

## 6. Dataset and Evaluation Environment

- 120 restaurants.
- 3,000 dishes.
- Six supported cities.
- 25 intent-evaluation cases in the Stage 1 run.
- 25 functional and security test cases in E01–E25.
- Dedicated PostgreSQL evaluation database: `twiggy_genie_test`.

Evaluation scripts were configured to use the test database rather than the production/local development database.

## 7. Evaluation Artifacts

The evaluation directory contains:

- `e01_e15_results.json`
- `e16_e20_results.json`
- `e21_e23_results.json`
- `m5_injection_test.json`
- `m6_metrics.json`
- `stage1_results.json`

Interactive E22, E24, and E25 checks were verified through the agent CLI and should be documented separately from the JSON reports.

## 8. Limitations and Future Improvements

- Calculate actual LLM API cost per request.
- Expand the number of natural-language and adversarial evaluation scenarios.
- Automate the interactive E22, E24, and E25 tests.
- Add broader load and concurrency testing.
- Evaluate semantic response accuracy independently of execution success.
- Add production deployment and monitoring validation.

## 9. Conclusion

Twiggy Genie completed the defined E01–E25 functional and security test suite with 25 passing checks.

The 25-case intent evaluation achieved a 100% execution rate, with an average latency of 5.45 seconds.

The evaluation demonstrates the implementation of core restaurant discovery, menu, cart, order approval, authentication, dietary guardrails, and MCP-powered agent workflows.

**Final status:** Functional and security validation completed for the defined test scenarios.
