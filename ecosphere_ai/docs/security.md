# EcoSphere AI Security Model

## Roles

- ESG Employee: read-only access to ESG department profiles in assigned scope.
- ESG Manager: manage department profiles in assigned or directly managed scope.
- ESG Auditor: read ESG department profiles across allowed companies.
- ESG Administrator: full EcoSphere AI access.

## Department Scope

Administrators assign departments on the user form under the EcoSphere AI tab.
This scope is intentionally explicit so later modules can reuse the same rule
pattern for carbon transactions, CSR records, policies, audits, reports, and
dashboard data.

Department scope is also synchronized automatically from ESG department
profiles. When a profile has an ESG manager, owner, contributors, or assigned
auditors, those users are granted access to that HR department in their ESG
scope.

## Company Boundary

A global company rule restricts ESG department profiles to the user's allowed
companies. Role rules then apply within that company boundary.
