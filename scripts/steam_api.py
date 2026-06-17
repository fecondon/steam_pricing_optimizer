from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import mlflow.sklearn
import pandas as pd
import numpy as np
import uvicorn
from scripts import llm_advisor, steam_games, steam_game_data, simulation

# Load the model from MLFlow
mlflow.set_tracking_uri('sqlite:///mlflow_tracking/mlflow.db')
client = mlflow.tracking.MlflowClient()
exp = client.get_experiment_by_name('Steam Game Pricing Optimization')
run = client.search_runs(experiment_ids=[exp.experiment_id], order_by=['start_time DESC'], max_results=1)
logged_model_uri = f'runs:/{run[0].info.run_id}/model'
try:
    model = mlflow.sklearn.load_model(logged_model_uri)
except Exception as e:
    print('Failed to load model from MLFlow: ', e)
    model = None

# Define app
app = FastAPI(title='Steam Game Price Optimizer API')

app.include_router(steam_games.router)
print('Games router loaded.')
app.include_router(steam_game_data.router)
print('Game data router loaded.')
app.include_router(llm_advisor.router)
print('LLM router loaded.')
app.include_router(simulation.router)
print('Simulation function loaded.')

# Allow React frontend to call API
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)


# Define input schema
class GameFeatures(BaseModel):
    discounted_price: float
    discount_percent: float
    is_new_release: int


# Define predict endpoint
@app.post('/predict')
def predict_conversion(data: GameFeatures):
    input_df = pd.DataFrame([data.dict()])
    prob = model.predict_proba(input_df)[:, 1][0]
    expected_revenue = data.discounted_price * prob
    return {
        'predicted_conversion_probability': round(prob, 4),
        'expected_revenue': round(expected_revenue, 2)
    }


# Run with: uvicorn steam_app:app --reload
if __name__ == '__main__':
    uvicorn.run('steam_api:app', host='0.0.0.0', port=8000,)
