# Service inventory

Scan `be9978cbc7c7ce5e` · 7 files · 0.010248 seconds

Static call evidence and heuristic classifications; every result requires human review.

| Service | Category | Purpose (guess) | Data sent (heuristic) | Evidence | Confidence | Needs human review | Status | Storage location |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AWS S3 | Cloud storage | Store application objects (catalog guess; review) | Content / transcripts / documents, Personal identifiers | [storage.py:7](report.html#evidence-0-0); [.env.example:6](report.html#evidence-0-1); [.env.example:7](report.html#evidence-0-2); [requirements.txt:5](report.html#evidence-0-3); [storage.py:1](report.html#evidence-0-4) | High | yes | active_call | Not determinable from code |
| OpenAI | AI API | Generate summaries or other AI output (catalog guess; review) | Content / transcripts / documents | [summarizer.py:9](report.html#evidence-1-0); [.env.example:1](report.html#evidence-1-1); [requirements.txt:1](report.html#evidence-1-2); [summarizer.py:3](report.html#evidence-1-3); [summarizer.py:5](report.html#evidence-1-4) | High | yes | active_call | Not determinable from code |
| Resend | Email | Send transactional email (catalog guess; review) | Service credential (own API key), Personal identifiers | [mailer.py:7](report.html#evidence-2-0); [.env.example:5](report.html#evidence-2-1); [mailer.py:8](report.html#evidence-2-2); [mailer.py:9](report.html#evidence-2-3) | High | yes | active_call | Not determinable from code |
| Segment | Analytics | Collect product usage events (catalog guess; review) | Personal identifiers, Usage events | [telemetry.py:6](report.html#evidence-3-0); [.env.example:3](report.html#evidence-3-1); [requirements.txt:3](report.html#evidence-3-2); [telemetry.py:1](report.html#evidence-3-3) | High | yes | active_call | Not determinable from code |
| Sentry | Error tracking | Collect application errors and diagnostic context (catalog guess; review) | Content / transcripts / documents, Personal identifiers | [telemetry.py:12](report.html#evidence-4-0); [.env.example:4](report.html#evidence-4-1); [requirements.txt:4](report.html#evidence-4-2); [telemetry.py:2](report.html#evidence-4-3) | High | yes | active_call | Not determinable from code |
| Stripe | Payments | Process customer payments (catalog guess; review) | Payment data, Personal identifiers | [billing.py:5](report.html#evidence-5-0); [.env.example:2](report.html#evidence-5-1); [billing.py:1](report.html#evidence-5-2); [requirements.txt:2](report.html#evidence-5-3) | High | yes | active_call | Not determinable from code |
| Twilio | Messaging | Send customer messages (catalog guess; review) | Unknown, needs human review | [requirements.txt:7](report.html#evidence-6-0) | Low | yes | declared_but_unused | Not determinable from code |

## Risks found

- **OpenAI:** Transcript or other content sent to an AI API
- **Segment:** Personal identifiers sent to analytics
- **Sentry:** Full request object sent to error tracker; may include sensitive fields

## Limitations

- Only sees code; cannot see manual CSV sharing, email, Zapier, spreadsheets, or vendor contracts.
- Static call sites do not prove execution in production or exhaustive data flow.
- Name-based classification can be wrong; generic variables remain Unknown.
- Python call tracing is limited to local assignments and known catalog methods; wrappers, dynamic URLs, branches, shadowing, and multi-layer flow may be missed or ambiguous.
- Other languages have dependency/config signals only; no confirmed call tracing.
- Storage location: Not determinable from code. No legal compliance or certification claim.
- Human review is required before sharing with a customer. Evidence snapshots may contain sensitive source.

High = recognized call and name-based data clues, not certainty about runtime flow or classification.
