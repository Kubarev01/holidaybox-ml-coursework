export type HorizonExceptRange = {
  start_date: string;
  end_date: string;
};

export type ForecastRequest = {
  model_version: string;
  store_ids: number[];
  horizon: {
    start_date: string;
    end_date: string;
    weeks?: number;
    except?: {
      dates: string[];
      ranges: HorizonExceptRange[];
    };
  };
};

export type ForecastItem = {
  forecast_week?: string;
  forecast_date?: string;
  units: number;
};

export type ForecastResult = {
  store_id: number;
  forecast: ForecastItem[];
};

export type ForecastError = {
  store_id: number;
  code: string;
  message: string;
};

export type ForecastResponse = {
  model_version: string;
  store_ids: number[];
  horizon: ForecastRequest["horizon"];
  results: ForecastResult[];
  errors: ForecastError[];
  meta: {
    requested_stores: number;
    success_stores: number;
    failed_stores: number;
  };
};

export type TrainResponse = {
  success: boolean;
  model_version: string;
  trained_stores: number;
  metrics_summary: Record<string, number>;
};

export type LoginRequest = {
  username: string;
  password: string;
};

export type TokenPair = {
  access_token: string;
  refresh_token: string;
  token_type: "bearer";
  expires_in: number;
};

export type UserResponse = {
  username: string;
};
