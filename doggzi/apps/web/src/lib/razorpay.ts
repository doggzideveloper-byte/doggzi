/** Razorpay Checkout.js: loaded on demand (never on every page), themed from tokens.css (never a hard-coded hex). */
declare global {
  interface Window {
    Razorpay?: new (options: Record<string, unknown>) => { open: () => void };
  }
}

let loading: Promise<void> | null = null;

function loadScript(): Promise<void> {
  if (window.Razorpay) return Promise.resolve();
  if (!loading) {
    loading = new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = "https://checkout.razorpay.com/v1/checkout.js";
      s.onload = () => resolve();
      s.onerror = () => { loading = null; reject(new Error("Couldn't load the payment screen. Check your connection and try again.")); };
      document.body.appendChild(s);
    });
  }
  return loading;
}

function brandOrange(): string {
  const v = getComputedStyle(document.documentElement).getPropertyValue("--dz-orange").trim();
  return v || "#F65322";
}

export interface CheckoutArgs {
  keyId: string;
  razorpayOrderId: string;
  amountPaise: number;
  currency?: string;
  name?: string;
  description: string;
  prefill?: { name?: string; contact?: string; email?: string };
  onSuccess: (razorpayPaymentId: string, razorpaySignature: string) => void;
  onDismiss?: () => void;
}

export async function openRazorpayCheckout(args: CheckoutArgs): Promise<void> {
  await loadScript();
  if (!window.Razorpay) throw new Error("Payment screen didn't load. Try again.");
  const rzp = new window.Razorpay({
    key: args.keyId,
    order_id: args.razorpayOrderId,
    amount: args.amountPaise,
    currency: args.currency || "INR",
    name: args.name || "Doggzi",
    description: args.description,
    image: "/brand/logo/doggzi-mark.png",
    theme: { color: brandOrange() },
    prefill: args.prefill,
    modal: { ondismiss: args.onDismiss },
    handler: (r: { razorpay_payment_id: string; razorpay_signature: string }) => args.onSuccess(r.razorpay_payment_id, r.razorpay_signature),
  });
  rzp.open();
}
