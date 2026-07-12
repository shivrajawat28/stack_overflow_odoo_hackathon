# Environmental Module

Phase 3 adds the environmental domain slice for EcoSphere AI.

## Core Records

- `esg.emission.factor`: approved factor catalog for carbon calculations.
- `esg.carbon.transaction`: department activity records that calculate kgCO2e.
- `esg.environment.goal`: department targets such as emission reduction.
- `esg.department.carbon.summary`: period rollups by scope.

## Carbon Calculation

Carbon emissions are calculated as:

```text
quantity * emission_factor.factor_value = emissions_kgco2e
```

Only confirmed carbon transactions contribute to department rollups.

## Department Rollups

Environmental records update the existing `esg.department.profile` fields:

- `total_carbon_emissions`
- `active_environmental_goal_count`
- `environmental_score`

This keeps dashboards, reports, and later AI recommendations working from one
department-level aggregate.
