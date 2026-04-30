export type PageListingContext = {
  url: string;
  title?: string;
  price?: string;
  currency?: string;
};

export type DealAnalysis = {
  score: number;
  listing: {
    title: string;
    price: string;
    shipping_cost: string;
    total_acquisition_cost: string;
    currency: string;
  };
  match: {
    product_family: string | null;
    variant: string | null;
    condition_band: string;
    confidence_score: number;
    reasons: string[];
  };
  benchmark?: {
    fair_value: string;
    low_expected: string;
    high_expected: string;
    comparable_count: number;
  } | null;
  decision?: {
    is_deal: boolean;
    discount_percent: string;
    expected_margin: string;
    reasons: string[];
  } | null;
};

