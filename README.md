# ReactorLab

Full-stack Chemical Engineering Material Balance Solver.

## Stack
- React + Vite frontend
- FastAPI backend

## Scope
Solves a steady-state single-reaction stoichiometric material balance from inlet molar flow rates and conversion of a selected basis reactant. CSTR, PFR, and Batch are descriptors only in this version; no kinetics, sizing, energy balance, or residence-time model is included.

## Run locally
Backend: `cd backend && pip install -r requirements.txt && uvicorn main:app --reload`

Frontend: `cd frontend && npm install && npm run dev`
