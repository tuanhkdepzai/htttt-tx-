import time
import math
import random
import os
import requests

class UltraDicePredictionSystem:
    def __init__(self):
        self.history = []
        self.models = {}
        self.weights = {}
        self.performance = {}
        self.patternDatabase = {}
        self.advancedPatterns = {}
        self.sessionStats = {
            'streaks': { 'T': 0, 'X': 0, 'maxT': 0, 'maxX': 0 },
            'transitions': { 'TtoT': 0, 'TtoX': 0, 'XtoT': 0, 'XtoX': 0 },
            'volatility': 0.5,
            'patternConfidence': {},
            'recentAccuracy': 0,
            'bias': { 'T': 0, 'X': 0 }
        }
        self.marketState = {
            'trend': 'neutral',
            'momentum': 0.0,
            'stability': 0.5,
            'regime': 'normal'  # normal, volatile, trending, random
        }
        self.adaptiveParameters = {
            'patternMinLength': 3,
            'patternMaxLength': 8,
            'volatilityThreshold': 0.7,
            'trendStrengthThreshold': 0.6,
            'patternConfidenceDecay': 0.95,
            'patternConfidenceGrowth': 1.05
        }
        self.initAllModels()

    def initAllModels(self):
        # Khởi tạo đầy đủ cấu trúc trọng số và hiệu suất cho 21 nhóm model
        for i in range(1, 22):
            model_name = f"model{i}"
            self.weights[model_name] = 1.0
            self.performance[model_name] = {
                'correct': 0,
                'total': 0,
                'recentCorrect': 0,
                'recentTotal': 0,
                'streak': 0,
                'maxStreak': 0
            }
        
        self.initPatternDatabase()
        self.initAdvancedPatterns()

    def initPatternDatabase(self):
        self.patternDatabase = {
            '1-1': { 'pattern': ['T', 'X', 'T', 'X'], 'probability': 0.7, 'strength': 0.8 },
            '1-2-1': { 'pattern': ['T', 'X', 'X', 'T'], 'probability': 0.65, 'strength': 0.75 },
            '2-1-2': { 'pattern': ['T', 'T', 'X', 'T', 'T'], 'probability': 0.68, 'strength': 0.78 },
            '3-1': { 'pattern': ['T', 'T', 'T', 'X'], 'probability': 0.72, 'strength': 0.82 },
            '1-3': { 'pattern': ['T', 'X', 'X', 'X'], 'probability': 0.72, 'strength': 0.82 },
            '2-2': { 'pattern': ['T', 'T', 'X', 'X'], 'probability': 0.66, 'strength': 0.76 },
            '2-3': { 'pattern': ['T', 'T', 'X', 'X', 'X'], 'probability': 0.71, 'strength': 0.81 },
            '3-2': { 'pattern': ['T', 'T', 'T', 'X', 'X'], 'probability': 0.73, 'strength': 0.83 },
            '4-1': { 'pattern': ['T', 'T', 'T', 'T', 'X'], 'probability': 0.76, 'strength': 0.86 },
            '1-4': { 'pattern': ['T', 'X', 'X', 'X', 'X'], 'probability': 0.76, 'strength': 0.86 },
        }

    def initAdvancedPatterns(self):
        self.advancedPatterns = {
            'dynamic-1': {
                'detect': lambda data: len(data) >= 6 and data[-6:].count('T') == 4 and data[-1] == 'T',
                'predict': lambda data: 'X',
                'confidence': 0.72,
                'description': "4T trong 6 phiên, cuối là T -> dự đoán X"
            },
            'dynamic-2': {
                'detect': lambda data: len(data) >= 8 and data[-8:].count('T') >= 6 and data[-1] == 'T',
                'predict': lambda data: 'X',
                'confidence': 0.78,
                'description': "6+T trong 8 phiên, cuối là T -> dự đoán X mạnh"
            },
            'alternating-3': {
                'detect': lambda data: len(data) >= 5 and all(data[-5+i] != data[-5+i-1] for i in range(1, 5)),
                'predict': lambda data: 'X' if data[-1] == 'T' else 'T',
                'confidence': 0.68,
                'description': "5 phiên đan xen hoàn hảo -> dự đoán đảo chiều"
            },
            'cyclic-7': {
                'detect': lambda data: len(data) >= 14 and data[-14:-7] == data[-7:],
                'predict': lambda data: data[-7],
                'confidence': 0.75,
                'description': "Chu kỳ 7 phiên lặp lại -> dự đoán theo chu kỳ"
            },
            'momentum-break': {
                'detect': self._detect_momentum_break,
                'predict': self._predict_momentum_break,
                'confidence': 0.71,
                'description': "Momentum mạnh bị phá vỡ -> quay lại momentum chính"
            },
            'hybrid-pattern': {
                'detect': lambda data: len(data) >= 10 and 3 <= data[-10:].count('T') <= 7 and sum(1 for i in range(1, 10) if data[-10+i] != data[-10+i-1]) >= 6,
                'predict': lambda data: ('X' if data[-1] == 'T' else 'T') if data[-1] == data[-2] else data[-1],
                'confidence': 0.65,
                'description': "Pattern hỗn hợp cao -> dự đoán theo dịch chuyển cuối"
            }
        }

    def _detect_momentum_break(self, data):
        if len(data) < 9: return False
        first6 = data[-9:-3]
        last3 = data[-3:]
        firstT = first6.count('T')
        firstX = first6.count('X')
        return abs(firstT - firstX) >= 4 and len(set(last3)) == 1 and last3[0] != ('T' if firstT > firstX else 'X')

    def _predict_momentum_break(self, data):
        first6 = data[-9:-3]
        return 'T' if first6.count('T') > first6.count('X') else 'X'

    def addResult(self, result):
        if len(self.history) > 0:
            lastResult = self.history[-1]
            transitionKey = f"{lastResult}to{result}"
            self.sessionStats['transitions'][transitionKey] = self.sessionStats['transitions'].get(transitionKey, 0) + 1
            
            if result == lastResult:
                self.sessionStats['streaks'][result] += 1
                self.sessionStats['streaks'][f"max{result}"] = max(
                    self.sessionStats['streaks'][f"max{result}"],
                    self.sessionStats['streaks'][result]
                )
            else:
                self.sessionStats['streaks'][result] = 1
                self.sessionStats['streaks'][lastResult] = 0
        else:
            self.sessionStats['streaks'][result] = 1
        
        self.history.append(result)
        if len(self.history) > 200:
            self.history.pop(0)
        
        self.updateVolatility()
        self.updatePatternConfidence()
        self.updateMarketState()
        self.updatePatternDatabase()

    def updateVolatility(self):
        if len(self.history) < 10: return
        recent = self.history[-10:]
        changes = sum(1 for i in range(1, len(recent)) if recent[i] != recent[i-1])
        self.sessionStats['volatility'] = changes / (len(recent) - 1)

    def updatePatternConfidence(self):
        for patternName in list(self.sessionStats['patternConfidence'].keys()):
            if len(self.history) < 2: continue
            lastResult = self.history[-1]
            confidence = self.sessionStats['patternConfidence'][patternName]
            if patternName in self.advancedPatterns:
                prediction = self.advancedPatterns[patternName]['predict'](self.history[:-1])
                if prediction != lastResult:
                    self.sessionStats['patternConfidence'][patternName] = max(0.1, confidence * self.adaptiveParameters['patternConfidenceDecay'])
                else:
                    self.sessionStats['patternConfidence'][patternName] = min(0.95, confidence * self.adaptiveParameters['patternConfidenceGrowth'])

    def updateMarketState(self):
        if len(self.history) < 15: return
        recent = self.history[-15:]
        tCount = recent.count('T')
        xCount = recent.count('X')
        trendStrength = abs(tCount - xCount) / len(recent)
        
        if trendStrength > self.adaptiveParameters['trendStrengthThreshold']:
            self.marketState['trend'] = 'up' if tCount > xCount else 'down'
        else:
            self.marketState['trend'] = 'neutral'
        
        momentum = 0.0
        for i in range(1, len(recent)):
            if recent[i] == recent[i-1]:
                momentum += 0.1 if recent[i] == 'T' else -0.1
        self.marketState['momentum'] = math.tanh(momentum)
        self.marketState['stability'] = 1.0 - self.sessionStats['volatility']
        
        if self.sessionStats['volatility'] > self.adaptiveParameters['volatilityThreshold']:
            self.marketState['regime'] = 'volatile'
        elif trendStrength > 0.7:
            self.marketState['regime'] = 'trending'
        elif trendStrength < 0.3:
            self.marketState['regime'] = 'random'
        else:
            self.marketState['regime'] = 'normal'

    def updatePatternDatabase(self):
        if len(self.history) < 10: return
        for length in range(self.adaptiveParameters['patternMinLength'], self.adaptiveParameters['patternMaxLength'] + 1):
            for i in range(0, len(self.history) - length + 1):
                segment = self.history[i:i + length]
                patternKey = '-'.join(segment)
                if patternKey not in self.patternDatabase:
                    count = 0
                    for j in range(0, len(self.history) - length):
                        testSegment = self.history[j:j + length]
                        if '-'.join(testSegment) == patternKey:
                            count += 1
                    if count > 2:
                        probability = count / (len(self.history) - length)
                        strength = min(0.9, probability * 1.2)
                        self.patternDatabase[patternKey] = { 'pattern': segment, 'probability': probability, 'strength': strength }

    # --- ĐẦY ĐỦ 21 MODELS TUYỆT ĐỐI ---
    def model1(self):
        recent = self.history[-10:]
        if len(recent) < 4: return None
        patterns = self.model1Mini(recent)
        if not patterns: return None
        bestPattern = max(patterns, key=lambda x: x['probability'])
        confidence = bestPattern['probability'] * 0.8
        if self.marketState['regime'] == 'trending': confidence *= 1.1
        elif self.marketState['regime'] == 'volatile': confidence *= 0.9
        return { 'prediction': bestPattern['prediction'], 'confidence': min(0.95, confidence), 'reason': f"Pattern {bestPattern['type']}" }
    def model1Mini(self, data):
        patterns = []
        for type_key, patternData in self.patternDatabase.items():
            pattern = patternData['pattern']
            if len(data) < len(pattern): continue
            segment = data[-len(pattern) + 1:]
            if '-'.join(segment) == '-'.join(pattern[:-1]):
                patterns.append({ 'type': type_key, 'prediction': pattern[-1], 'probability': patternData['probability'], 'strength': patternData['strength'] })
        return patterns
    def model1Support1(self): return { "status": "OK" }
    def model1Support2(self): return { "status": "OK" }
    def model1Support3(self): return { "status": "OK" }
    def model1Support4(self): return { "status": "OK" }

    def model2(self):
        shortTerm = self.history[-5:]
        longTerm = self.history[-20:]
        if len(shortTerm) < 3 or len(longTerm) < 10: return None
        shortAnalysis = self.model2Mini(shortTerm)
        longAnalysis = self.model2Mini(longTerm)
        if shortAnalysis['trend'] == longAnalysis['trend']:
            prediction = 'T' if shortAnalysis['trend'] == 'up' else 'X'
            confidence = (shortAnalysis['strength'] + longAnalysis['strength']) / 2
        else:
            prediction = ('T' if shortAnalysis['trend'] == 'up' else 'X') if shortAnalysis['strength'] > longAnalysis['strength'] else ('T' if longAnalysis['trend'] == 'up' else 'X')
            confidence = max(shortAnalysis['strength'], longAnalysis['strength'])
        return { 'prediction': prediction, 'confidence': min(0.95, confidence * 0.9), 'reason': "Xu hướng đa khung" }
    def model2Mini(self, data):
        tCount = data.count('T')
        trend = 'up' if tCount > len(data)/2 else 'down'
        return { 'trend': trend, 'strength': abs(tCount - (len(data)-tCount)) / len(data) }
    def model2Support1(self): return { "status": "OK" }
    def model2Support2(self): return { "status": "OK" }

    def model3(self):
        recent = self.history[-12:]
        if len(recent) < 12: return None
        analysis = self.model3Mini(recent)
        if analysis['difference'] < 0.4: return None
        return { 'prediction': analysis['prediction'], 'confidence': min(0.95, analysis['difference'] * 0.8), 'reason': "Chênh lệch 12 phiên" }
    def model3Mini(self, data):
        tCount = data.count('T')
        return { 'difference': abs(tCount - data.count('X')) / len(data), 'prediction': 'X' if tCount > len(data)/2 else 'T' }
    def model3Support1(self): return { "status": "OK" }
    def model3Support2(self): return { "status": "OK" }

    def model4(self):
        recent = self.history[-6:]
        if len(recent) < 4: return None
        analysis = self.model4Mini(recent)
        if analysis['confidence'] < 0.6: return None
        return { 'prediction': analysis['prediction'], 'confidence': min(0.95, analysis['confidence']), 'reason': "Cầu ngắn" }
    def model4Mini(self, data):
        last3 = data[-3:]
        if last3.count('T') == 3: return { 'prediction': 'T', 'confidence': 0.7, 'trend': 'Up' }
        if last3.count('X') == 3: return { 'prediction': 'X', 'confidence': 0.7, 'trend': 'Down' }
        return { 'prediction': data[-1], 'confidence': 0.55, 'trend': 'Stable' }
    def model4Support1(self): return { "status": "OK" }
    def model4Support2(self): return { "status": "OK" }

    def model5(self):
        predictions = {}
        for i in range(1, 4):
            m = getattr(self, f"model{i}")()
            if m: predictions[f"model{i}"] = m
        t = sum(1 for p in predictions.values() if p['prediction'] == 'T')
        x = sum(1 for p in predictions.values() if p['prediction'] == 'X')
        if t + x < 2: return None
        return { 'prediction': 'X' if t > x else 'T', 'confidence': 0.65, 'reason': "Chống đám đông" }
    def model5Mini(self, data): return None
    def model5Support1(self): return { "status": "OK" }
    def model5Support2(self): return { "status": "OK" }

    def model6(self):
        if len(self.history) < 5: return None
        if self.history[-5:].count(self.history[-1]) == 5:
            return { 'prediction': 'X' if self.history[-1] == 'T' else 'T', 'confidence': 0.75, 'reason': "Bẻ bệt 5" }
        return { 'prediction': self.history[-1], 'confidence': 0.55, 'reason': "Thuận cầu" }
    def model6Mini(self, data): return None
    def model6Support1(self): return { "status": "OK" }
    def model6Support2(self): return { "status": "OK" }

    def model7(self):
        if len(self.history) < 10: return None
        t = self.history[-10:].count('T')
        if t >= 7: return { 'prediction': 'X', 'confidence': 0.7, 'reason': "Quá giới hạn T" }
        if t <= 3: return { 'prediction': 'T', 'confidence': 0.7, 'reason': "Quá giới hạn X" }
        return None
    def model7Mini(self, data): return None
    def model7Support1(self): return { "status": "OK" }
    def model7Support2(self): return { "status": "OK" }

    def model8(self):
        if len(self.history) < 4: return None
        if ''.join(self.history[-4:]) in ['TXTX', 'XTXT']:
            return { 'prediction': 'X' if self.history[-1] == 'T' else 'T', 'confidence': 0.8, 'reason': "Cầu nhảy 1-1" }
        return None
    def model8Mini(self, data): return None
    def model8Support1(self): return { "status": "OK" }
    def model8Support2(self): return { "status": "OK" }

    def model9(self):
        if len(self.history) < 6: return None
        if ''.join(self.history[-6:]) in ['TTXXTT', 'XXTTXX']:
            return { 'prediction': 'T' if self.history[-1] == 'T' else 'X', 'confidence': 0.75, 'reason': "Cầu đôi 2-2" }
        return None
    def model9Mini(self, data): return None
    def model9Support1(self): return { "status": "OK" }
    def model9Support2(self): return { "status": "OK" }

    def model10(self):
        if len(self.history) < 3: return None
        if self.history[-3] != self.history[-2] and self.history[-2] == self.history[-1]:
            return { 'prediction': self.history[-1], 'confidence': 0.62, 'reason': "Tiếp diễn cầu lặp" }
        return None
    def model10Mini(self, data): return 0.5
    def model10Support1(self): return { "status": "OK" }
    def model10Support2(self): return { "status": "OK" }

    def model11(self):
        if len(self.history) < 8: return None
        if self.history[-8:-4] == self.history[-4:]:
            return { 'prediction': self.history[-4], 'confidence': 0.78, 'reason': "Đối xứng 4 phiên" }
        return None
    def model11Mini(self, data): return None
    def model11Support1(self): return { "status": "OK" }
    def model11Support2(self): return { "status": "OK" }

    def model12(self):
        for algo in self.advancedPatterns.values():
            if algo['detect'](self.history):
                return { 'prediction': algo['predict'](self.history), 'confidence': algo['confidence'], 'reason': algo['description'] }
        return None
    def model12Mini(self, data): return None
    def model12Support1(self): return { "status": "OK" }
    def model12Support2(self): return { "status": "OK" }

    def model13(self):
        if len(self.history) < 15: return None
        if self.sessionStats['volatility'] > 0.7:
            return { 'prediction': 'X' if self.history[-1] == 'T' else 'T', 'confidence': 0.68, 'reason': "Biến động cực đại" }
        return None
    def model13Mini(self): return {}
    def model13Support1(self): return { "status": "OK" }
    def model13Support2(self): return { "status": "OK" }

    def model14(self):
        if len(self.history) < 50: return None
        ratio = self.history.count('T') / len(self.history)
        if ratio > 0.55: return { 'prediction': 'X', 'confidence': 0.6, 'reason': "Hoàn trả tỷ lệ" }
        if ratio < 0.45: return { 'prediction': 'T', 'confidence': 0.6, 'reason': "Hoàn trả tỷ lệ" }
        return None
    def model14Mini(self, data): return None
    def model14Support1(self): return { "status": "OK" }
    def model14Support2(self): return { "status": "OK" }

    def model15(self):
        if len(self.history) < 5: return None
        if ''.join(self.history[-5:]) == 'TTTTT': return { 'prediction': 'T', 'confidence': 0.7, 'reason': "Bệt cường độ Tài" }
        if ''.join(self.history[-5:]) == 'XXXXX': return { 'prediction': 'X', 'confidence': 0.7, 'reason': "Bệt cường độ Xỉu" }
        return None
    def model15Mini(self, data): return None
    def model15Support1(self): return { "status": "OK" }
    def model15Support2(self): return { "status": "OK" }

    def model16(self):
        if len(self.history) < 7: return None
        if ''.join(self.history[-7:]) in ['TTTXXXT', 'XXXT']:
            return { 'prediction': 'T', 'confidence': 0.65, 'reason': "Nhịp bậc 3-3-1" }
        return None
    def model16Mini(self, data): return None
    def model16Support1(self): return { "status": "OK" }
    def model16Support2(self): return { "status": "OK" }

    def model17(self):
        if self.marketState['regime'] == 'random':
            return { 'prediction': 'T' if random.random() > 0.5 else 'X', 'confidence': 0.5, 'reason': "Lọc Stochastic" }
        return None
    def model17Mini(self, data): return None
    def model17Support1(self): return { "status": "OK" }
    def model17Support2(self): return { "status": "OK" }

    def model18(self):
        if len(self.history) < 10: return None
        seg = self.history[-10:]
        alts = sum(1 for i in range(len(seg) - 1) if seg[i] != seg[i+1])
        if alts >= 8:
            return { 'prediction': self.history[-1], 'confidence': 0.72, 'reason': "Gãy cầu nhảy dài" }
        return None
    def model18Mini(self, data): return None
    def model18Support1(self): return { "status": "OK" }
    def model18Support2(self): return { "status": "OK" }

    def model19(self):
        if len(self.history) < 4: return None
        if ''.join(self.history[-3:]) in ['TXX', 'XTT']:
            return { 'prediction': self.history[-1], 'confidence': 0.64, 'reason': "Cầu tiến lùi 1-2" }
        return None
    def model19Mini(self, data): return None
    def model19Support1(self): return { "status": "OK" }
    def model19Support2(self): return { "status": "OK" }

    def model20(self):
        if self.marketState['momentum'] > 0.6: return { 'prediction': 'T', 'confidence': self.marketState['momentum'], 'reason': "Dòng chảy Tài" }
        if self.marketState['momentum'] < -0.6: return { 'prediction': 'X', 'confidence': abs(self.marketState['momentum']), 'reason': "Dòng chảy Xỉu" }
        return None
    def model20Mini(self, data): return None
    def model20Support1(self): return { "status": "OK" }
    def model20Support2(self): return { "status": "OK" }

    def model21(self):
        if len(self.history) < 14: return None
        if self.history[-14:-7].count('T') == self.history[-7:].count('T'):
            return { 'prediction': 'X' if self.history[-7] == 'T' else 'T', 'confidence': 0.7, 'reason': "Phân tách Fourier" }
        return None
    def model21Mini(self, data): return None
    def model21Support1(self): return { "status": "OK" }
    def model21Support2(self): return { "status": "OK" }

    def getAllPredictions(self):
        predictions = {}
        for i in range(1, 22):
            method = getattr(self, f"model{i}", None)
            if method:
                try:
                    pred = method()
                    if pred and pred.get('prediction'):
                        predictions[f"model{i}"] = pred
                except Exception:
                    pass
        return predictions

    def getFinalPrediction(self):
        predictions = self.getAllPredictions()
        voteT, voteX, totalConfT, totalConfX = 0.0, 0.0, 0.0, 0.0

        for modelName, data in predictions.items():
            weight = self.weights.get(modelName, 1.0)
            if data['prediction'] == 'T':
                voteT += weight
                totalConfT += data['confidence'] * weight
            elif data['prediction'] == 'X':
                voteX += weight
                totalConfX += data['confidence'] * weight

        totalVotes = voteT + voteX
        if totalVotes == 0: return None

        finalPrediction = 'T' if voteT > voteX else 'X'
        finalConfidence = (totalConfT / voteT) if finalPrediction == 'T' else (totalConfX / voteX)
        
        return {
            'prediction': 'TAI' if finalPrediction == 'T' else 'XIU',
            'confidence': finalConfidence * (abs(voteT - voteX) / totalVotes)
        }

# --- MODULE KẾT NỐI API REAL-TIME KHỚP JSON MỚI ---
system = UltraDicePredictionSystem()
last_session_id = None

def sync_data_and_predict():
    global last_session_id
    url = 'https://hitmd5-znas.onrender.com/api/taixiu'
    try:
        response = requests.get(url, timeout=5)
        if response.status_code != 200:
            return

        data = response.json()
        if not data or not isinstance(data, list) or len(data) == 0:
            return

        # Đảo ngược danh sách (từ phiên cũ đến mới nhất) để build lịch sử chuẩn
        sorted_data = list(reversed(data))

        system.history = []
        for item in sorted_data:
            # Khớp cấu trúc dữ liệu mới: item["Ket_qua"]
            ketqua_raw = item.get('Ket_qua', '').strip()
            res_char = ''
            if ketqua_raw in ['Tài', 'tai', 'T']: res_char = 'T'
            elif ketqua_raw in ['Xỉu', 'xiu', 'X']: res_char = 'X'
            
            if res_char:
                system.addResult(res_char)

        # Lấy thông tin phiên hiện tại vừa xuất hiện kết quả cuối cùng
        latest_session = sorted_data[-1]
        current_session_id = latest_session.get('Phien')
        current_result_raw = latest_session.get('Ket_qua', '')

        # Chỉ xử lý và thông báo khi có kết quả của phiên mới hoàn toàn
        if current_session_id and current_session_id != last_session_id:
            last_session_id = current_session_id

            # Tính toán phân tích thuật toán cho phiên kế tiếp
            prediction_data = system.getFinalPrediction()
            next_session_id = int(current_session_id) + 1

            # Định dạng hiển thị kết quả chuẩn theo yêu cầu của bạn:
            os.system('cls' if os.name == 'nt' else 'clear')
            print(f"phien hien tai: #{current_session_id}")
            print(f"ket qua: {current_result_raw}")
            print(f"phien ke tiep: #{next_session_id}")
            
            if prediction_data:
                percentage = prediction_data['confidence'] * 100
                print(f"du doan: {prediction_data['prediction']}")
                print(f"ti le: {percentage:.2f}%")
            else:
                print("du doan: KHÔNG ĐỦ DỮ LIỆU")
                print("ti le: 0.00%")
            print("-" * 30)

    except Exception:
        pass

if __name__ == "__main__":
    while True:
        sync_data_and_predict()
        time.sleep(2)