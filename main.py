# main.py
import joblib
import json
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict

# 1. تهيئة التطبيق
app = FastAPI(title="Epilepsy Detection API")

# 2. تحميل الموديل وأسماء الميزات عند بدء التشغيل
try:
    model = joblib.load("rf_model.joblib")
    with open("rf_features.json", "r") as f:
        features_data = json.load(f)
        feature_names = features_data["features"]
    print("Model and features loaded successfully.")
except Exception as e:
    print(f"Error loading model files: {e}")
    # في حالة التشغيل الحقيقي يجب معالجة هذا الخطأ بشكل أفضل

# 3. تعريف شكل البيانات المتوقع استقبالها
class InputData(BaseModel):
    # نستقبل البيانات كقاموس (اسم العمود: القيمة)
    data: Dict[str, float] 

@app.get("/")
def home():
    return {"message": "Epilepsy Detection API is running!"}

@app.post("/predict")
def predict(input_data: InputData):
    try:
        # تحويل البيانات المدخلة إلى DataFrame بنفس ترتيب التدريب
        # نستخدم feature_names لضمان ترتيب الأعمدة الصحيح
        input_df = pd.DataFrame([input_data.data])
        
        # التأكد من وجود كل الأعمدة المطلوبة (تعبئة المفقود بـ 0 أو حسب المنطق الخاص بك)
        # يفضل أن يرسل العميل البيانات كاملة
        input_df = input_df.reindex(columns=feature_names, fill_value=0)
        
        # عمل التوقع
        prediction = model.predict(input_df)
        probability = model.predict_proba(input_df).max()
        
        # النتيجة (0 أو 1 حسب تصنيفك في النوت بوك)
        result = "Epileptic" if prediction[0] == 1 else "Non-Epileptic"
        
        return {
            "prediction": int(prediction[0]),
            "label": result,
            "confidence": float(probability)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# لتشغيل السيرفر محلياً للتجربة:
# uvicorn main:app --reload 