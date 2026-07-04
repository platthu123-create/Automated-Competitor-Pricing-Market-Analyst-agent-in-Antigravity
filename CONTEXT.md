# 5-Day Google AI Agent Capstone
## Automated Competitor Pricing & Market Analyst Multi-Agent System

This workspace contains the Automated Competitor Pricing & Market Analyst multi-agent system project.

### Development Guidelines

1. **Test-Driven Development (TDD)**
   - All components, functions, and agents must be developed using a TDD approach.
   - Write tests prior to implementing functionality. Ensure high test coverage and validation of edge cases.

2. **Strict STRIDE Threat Modeling**
   - Address the following categories in the architecture and code implementation:
     - **Spoofing**: Implement robust authentication and identity verification.
     - **Tampering**: Secure data transmission and verify the integrity of input/output data.
     - **Repudiation**: Maintain comprehensive, secure audit logging of all system and agent actions.
     - **Information Disclosure**: Prevent unauthorized access to sensitive competitive data or agent configurations.
     - **Denial of Service**: Gracefully handle resource limitations and control execution flow limits.
     - **Elevation of Privilege**: Restrict agent permissions to the absolute minimum necessary (Least Privilege Principle).

3. **External Command Execution Restriction**
   - Execution of unchecked external bash or system shell commands is strictly denied.
   - Any external interaction must go through vetted, pre-defined safe API boundaries or sanitization filters.

4. **Safe File Processing**
   - All file readers, parsers, and processors must handle empty, partially complete, or corrupted files gracefully.
   - Implement structured error handling, schema validations, and fallback mechanisms for all data ingest operations.
