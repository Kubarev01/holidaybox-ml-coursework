from sklearn.metrics import mean_absolute_error
import numpy as np


class EvaluationService:
    @staticmethod
    def smape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        return float(
            100 * np.mean(
                2 * np.abs(y_pred - y_true) /
                (np.abs(y_true) + np.abs(y_pred) + 1e-8)
            )
        )

    @staticmethod
    def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        return float(mean_absolute_error(y_true, y_pred))