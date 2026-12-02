from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Literal

app = FastAPI(title="ReactorLab Material Balance API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

class Species(BaseModel):
    name: str = Field(min_length=1, max_length=30)
    role: Literal["reactant", "product"]
    coefficient: float = Field(gt=0)
    feed_mol_per_h: float = Field(ge=0)

class BalanceRequest(BaseModel):
    reactor_type: Literal["CSTR", "PFR", "Batch"]
    reaction_name: str = "Reaction 1"
    species: List[Species] = Field(min_length=2)
    basis_reactant: str
    conversion_percent: float = Field(ge=0, le=100)

@app.get("/")
def root():
    return {"message": "ReactorLab API is running"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/solve")
def solve(req: BalanceRequest):
    names = [s.name.strip() for s in req.species]
    if len(set(n.lower() for n in names)) != len(names):
        raise HTTPException(400, "Species names must be unique.")
    basis = next((s for s in req.species if s.name == req.basis_reactant), None)
    if basis is None:
        raise HTTPException(400, "Basis reactant was not found.")
    if basis.role != "reactant":
        raise HTTPException(400, "The basis species must be a reactant.")
    if basis.feed_mol_per_h <= 0:
        raise HTTPException(400, "Basis reactant feed must be greater than zero.")

    extent = basis.feed_mol_per_h * req.conversion_percent / 100.0 / basis.coefficient
    rows, total_in, total_out = [], 0.0, 0.0
    for s in req.species:
        nu = -s.coefficient if s.role == "reactant" else s.coefficient
        outlet = s.feed_mol_per_h + nu * extent
        if outlet < -1e-9:
            raise HTTPException(400, f"Calculated outlet flow for {s.name} is negative. Check feed, stoichiometry, basis, and conversion.")
        outlet = max(0.0, outlet)
        total_in += s.feed_mol_per_h
        total_out += outlet
        rows.append({"name": s.name, "role": s.role, "coefficient": s.coefficient,
                     "inlet_mol_per_h": s.feed_mol_per_h, "change_mol_per_h": nu * extent,
                     "outlet_mol_per_h": outlet, "inlet_mole_fraction": None, "outlet_mole_fraction": None})
    for row in rows:
        row["inlet_mole_fraction"] = row["inlet_mol_per_h"] / total_in if total_in else 0
        row["outlet_mole_fraction"] = row["outlet_mol_per_h"] / total_out if total_out else 0
    return {"reactor_type": req.reactor_type, "reaction_name": req.reaction_name,
            "basis_reactant": req.basis_reactant, "conversion_percent": req.conversion_percent,
            "extent_mol_per_h": extent, "total_inlet_mol_per_h": total_in,
            "total_outlet_mol_per_h": total_out, "net_molar_change_mol_per_h": total_out-total_in,
            "species": rows,
            "note": "Molar flow totals need not be equal when the reaction changes the total number of moles."}
