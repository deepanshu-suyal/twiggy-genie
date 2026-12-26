
import { useEffect, useState } from "react";
import {
  UtensilsCrossed,
  MessageSquare,
  History,
  Settings,
  Plus,
  ShoppingBag,
  Send,
  Paperclip,
  MapPin,
  Star,
  Minus,
  Trash2,
  Sparkles,
  ChefHat,
  PanelRightClose,
  X,
  Clock,
} from "lucide-react";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const CITIES = [
  "Bengaluru",
  "Mumbai",
  "Delhi",
  "Hyderabad",
  "Chennai",
  "Pune",
];

const CUISINE_IMAGES = {
  "South Indian":
    "https://images.unsplash.com/photo-1589301760014-d929f3979dbc?w=500",
  "North Indian":
    "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=500",
  Chinese:
    "https://images.unsplash.com/photo-1525755662778-989d0524087e?w=500",
  Biryani:
    "https://images.unsplash.com/photo-1563379091339-03246963d96c?w=500",
  "Street Food":
    "https://images.unsplash.com/photo-1601050690597-df0568f70950?w=500",
  Healthy:
    "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=500",
  Desserts:
    "https://images.unsplash.com/photo-1488477181946-6428a0291777?w=500",
  Seafood:
    "https://images.unsplash.com/photo-1559737558-2f5a35f4523b?w=500",
};

function App() {
  // Authentication
  const [apiToken, setApiToken] = useState(
    () => sessionStorage.getItem("twiggy_token") || ""
  );
  const [authLoading, setAuthLoading] = useState(true);
  const [authMode, setAuthMode] = useState("login");
  const [authEmail, setAuthEmail] = useState("");
  const [authPassword, setAuthPassword] = useState("");
  const [authDiet, setAuthDiet] = useState("veg");
  const [authAllergens, setAuthAllergens] = useState("");
  const [authCity, setAuthCity] = useState("Bengaluru");
  const [authBudget, setAuthBudget] = useState("1000");
  const [authError, setAuthError] = useState("");
  const [authSubmitting, setAuthSubmitting] = useState(false);

  // Restaurants
  const [restaurants, setRestaurants] = useState([]);
  const [loadingRestaurants, setLoadingRestaurants] = useState(true);
  const [restaurantError, setRestaurantError] = useState("");
  const [selectedCity, setSelectedCity] = useState("Bengaluru");

  // Menu
  const [selectedRestaurant, setSelectedRestaurant] = useState(null);
  const [menu, setMenu] = useState([]);
  const [loadingMenu, setLoadingMenu] = useState(false);
  const [menuError, setMenuError] = useState("");

  // Cart
  const [cart, setCart] = useState([]);
  const [cartLoading, setCartLoading] = useState(false);
  const [cartError, setCartError] = useState("");
  const [showCart, setShowCart] = useState(true);

  // Orders and page navigation
  const [activePage, setActivePage] = useState("assistant");
  const [orders, setOrders] = useState([]);
  const [ordersLoading, setOrdersLoading] = useState(false);
  const [ordersError, setOrdersError] = useState("");
  const [selectedOrder, setSelectedOrder] = useState(null);

  // Account settings and profile
  const [profile, setProfile] = useState(null);
  const [profileLoading, setProfileLoading] = useState(false);
  const [profileError, setProfileError] = useState("");
  const [profileMessage, setProfileMessage] = useState("");
  const [addressDraft, setAddressDraft] = useState("");
  const [savingAddress, setSavingAddress] = useState(false);

  // Chat
  const [message, setMessage] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [conversationId, setConversationId] = useState(() => {
    let existing = sessionStorage.getItem("twiggy_conversation_id");
    if (!existing) {
      existing = `genie-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
      sessionStorage.setItem("twiggy_conversation_id", existing);
    }
    return existing;
  });
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text:
        "Hey! I'm Genie, your personal food ordering assistant.\n\n" +
        "I can discover restaurants, explore menus, manage your cart " +
        "and help you place orders. What are you craving today?",
    },
  ]);

  // Restore an existing customer session. Evaluation users are created only
  // through the dedicated backend evaluation endpoint, never by the UI.
  useEffect(() => {
    const token = sessionStorage.getItem("twiggy_token");
    if (token) setApiToken(token);
    setAuthLoading(false);
  }, []);

  // Fetch restaurants
  useEffect(() => {
    async function fetchRestaurants() {
      try {
        setLoadingRestaurants(true);
        setRestaurantError("");

        const response = await fetch(`${API_URL}/restaurants/`);

        if (!response.ok) {
          throw new Error("Unable to fetch restaurants");
        }

        const data = await response.json();
        setRestaurants(data);
      } catch (error) {
        console.error(error);
        setRestaurantError(
          "Unable to load restaurants. Check your backend."
        );
      } finally {
        setLoadingRestaurants(false);
      }
    }

    fetchRestaurants();
  }, []);

  // Load authenticated user's cart
  async function loadCart(token = apiToken) {
    if (!token) return;

    setCartLoading(true);
    setCartError("");

    try {
      const headers = {
        Authorization: `Bearer ${token}`,
      };

      const response = await fetch(`${API_URL}/cart/`, {
        headers,
      });

      if (!response.ok) {
        if (response.status === 401) {
          sessionStorage.removeItem("twiggy_token");
        }
        throw new Error("Unable to load your cart");
      }

      const cartData = await response.json();

      const enrichedItems = await Promise.all(
        cartData.items.map(async (item) => {
          const dishResponse = await fetch(
            `${API_URL}/dishes/${item.dish_id}`,
            { headers }
          );

          if (!dishResponse.ok) {
            throw new Error(`Unable to load dish ${item.dish_id}`);
          }

          const dish = await dishResponse.json();

          return {
            ...dish,
            dish_id: item.dish_id,
            quantity: item.quantity,
            price: Number(dish.price),
          };
        })
      );

      setCart(enrichedItems);
    } catch (error) {
      console.error("Cart error:", error);
      setCartError(error.message);
    } finally {
      setCartLoading(false);
    }
  }

  // Load cart after authentication
  useEffect(() => {
    if (apiToken) {
      loadCart(apiToken);
    }
  }, [apiToken]);

  // Load orders belonging to the authenticated user
  async function loadOrders(token = apiToken) {
    if (!token) return;

    try {
      setOrdersLoading(true);
      setOrdersError("");

      const response = await fetch(`${API_URL}/orders/`, {
        headers: { Authorization: `Bearer ${token}` },
      });

      if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.detail || "Unable to load your orders.");
      }

      const data = await response.json();
      setOrders(Array.isArray(data) ? data : []);
    } catch (error) {
      console.error("Orders error:", error);
      setOrdersError(error.message);
    } finally {
      setOrdersLoading(false);
    }
  }

  useEffect(() => {
    if (apiToken) loadOrders(apiToken);
  }, [apiToken]);

  // Load the authenticated user's profile for Settings
  async function loadProfile(token = apiToken) {
    if (!token) return;

    try {
      setProfileLoading(true);
      setProfileError("");
      setProfileMessage("");

      const response = await fetch(`${API_URL}/api/auth/me`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "Unable to load your profile.");
      }

      setProfile(data);
      setAddressDraft(data.address || "");
    } catch (error) {
      console.error("Profile error:", error);
      setProfileError(error.message);
    } finally {
      setProfileLoading(false);
    }
  }

  // Keep the sidebar identity in sync with the authenticated account.
  useEffect(() => {
    if (apiToken) {
      loadProfile(apiToken);
    } else {
      setProfile(null);
    }
  }, [apiToken]);

  async function saveDeliveryAddress(event) {
    event.preventDefault();
    const address = addressDraft.trim();
    if (!address) {
      setProfileError("Please enter a delivery address.");
      return;
    }

    try {
      setSavingAddress(true);
      setProfileError("");
      setProfileMessage("");

      const response = await fetch(`${API_URL}/api/auth/me/address`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${apiToken}`,
        },
        body: JSON.stringify({ address }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "Unable to update your address.");
      }

      setProfile((previous) => ({ ...previous, address }));
      setProfileMessage("Delivery address updated successfully.");
    } catch (error) {
      setProfileError(error.message);
    } finally {
      setSavingAddress(false);
    }
  }

  async function clearDemoSession() {
    const confirmed = window.confirm("Are you sure you want to log out?");
    if (!confirmed) return;

    try {
      if (apiToken) {
        await fetch(`${API_URL}/api/auth/logout`, {
          method: "POST",
          headers: { Authorization: `Bearer ${apiToken}` },
        });
      }
    } catch (error) {
      console.error("Logout request failed:", error);
    } finally {
      sessionStorage.removeItem("twiggy_token");
      sessionStorage.removeItem("twiggy_conversation_id");
      setApiToken("");
      setCart([]);
      setOrders([]);
      setProfile(null);
      setProfileMessage("");
      setActivePage("assistant");
    }
  }

  async function handleAuthentication(event) {
    event.preventDefault();
    setAuthError("");

    const email = authEmail.trim().toLowerCase();
    if (!email || !authPassword) {
      setAuthError("Please enter your email and password.");
      return;
    }

    const isRegister = authMode === "register";
    const endpoint = isRegister ? "/api/auth/register" : "/api/auth/login";
    const payload = isRegister
      ? {
          email,
          password: authPassword,
          diet: authDiet,
          allergens: authAllergens.split(",").map((item) => item.trim()).filter(Boolean),
          city: authCity,
          budget: Number(authBudget),
        }
      : { email, password: authPassword };

    if (isRegister && (!Number.isFinite(payload.budget) || payload.budget <= 0)) {
      setAuthError("Please enter a valid budget greater than zero.");
      return;
    }

    try {
      setAuthSubmitting(true);
      const response = await fetch(`${API_URL}${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        const detail = data.detail;
        const message = Array.isArray(detail)
          ? detail.map((item) => item.msg || "Invalid input").join("; ")
          : (typeof detail === "string" ? detail : "Authentication failed. Please check your details.");
        throw new Error(message);
      }
      if (!data.access_token) throw new Error("The server did not return an access token.");

      sessionStorage.setItem("twiggy_token", data.access_token);
      setApiToken(data.access_token);
      setSelectedCity(isRegister ? authCity : selectedCity);
      setAuthPassword("");
      setAuthError("");
    } catch (error) {
      console.error("Authentication error:", error);
      setAuthError(error.message || "Unable to connect to the authentication service.");
    } finally {
      setAuthSubmitting(false);
    }
  }

  async function cancelMyOrder(orderId) {
    if (!window.confirm("Are you sure you want to cancel this order?")) return;

    try {
      const response = await fetch(`${API_URL}/orders/${orderId}/cancel`, {
        method: "POST",
        headers: { Authorization: `Bearer ${apiToken}` },
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "Unable to cancel this order.");
      }
      await loadOrders();
      setSelectedOrder(data);
    } catch (error) {
      window.alert(error.message);
    }
  }

  // Open restaurant menu
  async function openMenu(restaurant) {
    setSelectedRestaurant(restaurant);
    setMenu([]);
    setMenuError("");
    setLoadingMenu(true);

    try {
      const response = await fetch(
        `${API_URL}/restaurants/${restaurant.id}/menu`
      );

      if (!response.ok) {
        throw new Error("Unable to fetch restaurant menu");
      }

      const data = await response.json();
      setMenu(data.dishes || []);
    } catch (error) {
      console.error(error);
      setMenuError(error.message);
    } finally {
      setLoadingMenu(false);
    }
  }

  // Add dish to backend cart
  async function addDishToCart(dish) {
    if (!apiToken) {
      setCartError("Please wait for authentication to finish.");
      return;
    }

    try {
      setCartError("");

      const response = await fetch(`${API_URL}/cart/items`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${apiToken}`,
        },
        body: JSON.stringify({
          dish_id: dish.id,
          quantity: 1,
        }),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || "Unable to add dish");
      }

      await loadCart();
    } catch (error) {
      console.error(error);
      setCartError(error.message);
    }
  }

  // Update or remove cart item
  async function updateQuantity(item, change) {
    if (!apiToken) return;

    const newQuantity = item.quantity + change;

    try {
      setCartError("");

      const url = `${API_URL}/cart/items/${item.dish_id}`;

      const response =
        newQuantity <= 0
          ? await fetch(url, {
              method: "DELETE",
              headers: {
                Authorization: `Bearer ${apiToken}`,
              },
            })
          : await fetch(url, {
              method: "PATCH",
              headers: {
                "Content-Type": "application/json",
                Authorization: `Bearer ${apiToken}`,
              },
              body: JSON.stringify({
                quantity: newQuantity,
              }),
            });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || "Cart update failed");
      }

      await loadCart();
    } catch (error) {
      console.error(error);
      setCartError(error.message);
    }
  }

  // Send a message to the real FastAPI -> LangGraph -> Gemini -> MCP agent.
  async function sendMessage(text = message) {
    const trimmed = text.trim();
    if (!trimmed || isSending) return;

    if (!apiToken) {
      setMessages((previous) => [
        ...previous,
        { role: "user", text: trimmed },
        { role: "assistant", text: "Authentication is still loading. Please try again in a moment." },
      ]);
      return;
    }

    setMessages((previous) => [...previous, { role: "user", text: trimmed }]);
    setMessage("");
    setIsSending(true);

    try {
      const response = await fetch(`${API_URL}/chat/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${apiToken}`,
        },
        body: JSON.stringify({
          message: trimmed,
          conversation_id: conversationId,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || `Genie request failed (${response.status})`);
      }

      if (!data.success) {
        throw new Error(data.error || "Genie could not process your message.");
      }

      let answer = data.response;
      if (Array.isArray(answer)) {
        answer = answer
          .filter((part) => part && part.type === "text")
          .map((part) => part.text || "")
          .join("\n");
      } else if (answer && typeof answer === "object") {
        answer = answer.text || JSON.stringify(answer, null, 2);
      }

      setMessages((previous) => [
        ...previous,
        { role: "assistant", text: String(answer || "I couldn't generate a response.") },
      ]);

      // Refresh the cart after an agent action such as add_to_cart.
      await loadCart();
    } catch (error) {
      console.error("Genie chat error:", error);
      setMessages((previous) => [
        ...previous,
        { role: "assistant", text: `Sorry, I couldn't reach Genie. ${error.message}` },
      ]);
    } finally {
      setIsSending(false);
    }
  }

  function startNewConversation() {
    const nextId = `genie-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    sessionStorage.setItem("twiggy_conversation_id", nextId);
    setConversationId(nextId);
    setMessages([
      {
        role: "assistant",
        text: "Hey! I'm Genie, your personal food ordering assistant. What would you like to eat today?",
      },
    ]);
    setMessage("");
  }

  // Calculations
  const filteredRestaurants = restaurants.filter(
    (restaurant) => restaurant.city === selectedCity
  );

  const totalItems = cart.reduce(
    (sum, item) => sum + item.quantity,
    0
  );

  const subtotal = cart.reduce(
    (sum, item) => sum + item.price * item.quantity,
    0
  );

  const profileEmail = profile?.email || "";
  const profileName =
    profile?.name ||
    profile?.full_name ||
    (profileEmail
      ? profileEmail
          .split("@")[0]
          .replace(/[._-]+/g, " ")
          .replace(/\b\w/g, (character) => character.toUpperCase())
      : "Account");
  const profileInitial = profileName.trim().charAt(0).toUpperCase() || "A";

  if (authLoading) {
    return (
      <div style={{ minHeight: "100vh", display: "grid", placeItems: "center", background: "#10131b", color: "#fff", fontFamily: "inherit" }}>
        <p>Loading Twiggy Genie...</p>
      </div>
    );
  }

  if (!apiToken) {
    const fieldStyle = { width: "100%", boxSizing: "border-box", padding: "12px 13px", borderRadius: "9px", border: "1px solid #41495a", background: "#11151e", color: "#fff", font: "inherit", outline: "none" };
    const labelStyle = { display: "grid", gap: "7px", color: "#d8dbe3", fontSize: "13px", fontWeight: 600 };
    return (
      <div style={{ minHeight: "100vh", display: "grid", placeItems: "center", padding: "24px", boxSizing: "border-box", background: "radial-gradient(circle at top, #252b38 0%, #10131b 55%)", color: "#fff", fontFamily: "inherit" }}>
        <div style={{ width: "min(440px, 100%)", background: "#191d27", border: "1px solid #343a49", borderRadius: "18px", padding: "30px", boxSizing: "border-box", boxShadow: "0 24px 70px rgba(0,0,0,.35)" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "12px", marginBottom: "25px" }}>
            <div style={{ width: "46px", height: "46px", display: "grid", placeItems: "center", borderRadius: "13px", background: "#efa94d", color: "#171717" }}><UtensilsCrossed size={24} /></div>
            <div><h1 style={{ margin: 0, fontSize: "25px" }}>Twiggy<span style={{ color: "#efa94d" }}>Genie</span></h1><p style={{ margin: "4px 0 0", color: "#a5a9b6", fontSize: "10px", letterSpacing: "1.5px" }}>YOUR AI FOOD COMPANION</p></div>
          </div>
          <h2 style={{ margin: "0 0 7px", fontSize: "23px" }}>{authMode === "login" ? "Welcome back" : "Create your account"}</h2>
          <p style={{ margin: "0 0 22px", color: "#a5a9b6", fontSize: "13px" }}>{authMode === "login" ? "Sign in to continue ordering with Genie." : "Set up your profile to get food recommendations."}</p>
          <form onSubmit={handleAuthentication} style={{ display: "grid", gap: "15px" }}>
            <label style={labelStyle}>Email address<input type="email" autoComplete="email" required value={authEmail} onChange={(event) => setAuthEmail(event.target.value)} placeholder="you@example.com" style={fieldStyle} /></label>
            <label style={labelStyle}>Password<input type="password" autoComplete={authMode === "login" ? "current-password" : "new-password"} minLength={8} maxLength={128} required value={authPassword} onChange={(event) => setAuthPassword(event.target.value)} placeholder="At least 8 characters" style={fieldStyle} /></label>
            {authMode === "register" && <>
              <label style={labelStyle}>Dietary preference<select value={authDiet} onChange={(event) => setAuthDiet(event.target.value)} style={fieldStyle}><option value="veg">Vegetarian</option><option value="jain">Jain</option><option value="eggetarian">Eggetarian</option><option value="nonveg">Non-vegetarian</option></select></label>
              <label style={labelStyle}>Allergens <span style={{ color: "#858c9b", fontWeight: 400 }}>(comma separated, optional)</span><input value={authAllergens} onChange={(event) => setAuthAllergens(event.target.value)} placeholder="peanut, dairy, soy" style={fieldStyle} /></label>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "12px" }}>
                <label style={labelStyle}>City<select value={authCity} onChange={(event) => setAuthCity(event.target.value)} style={fieldStyle}>{CITIES.map((city) => <option key={city} value={city}>{city}</option>)}</select></label>
                <label style={labelStyle}>Budget (₹)<input type="number" min="1" max="100000" step="1" required value={authBudget} onChange={(event) => setAuthBudget(event.target.value)} style={fieldStyle} /></label>
              </div>
            </>}
            {authError && <p role="alert" style={{ margin: 0, padding: "11px", borderRadius: "8px", background: "#3a2026", color: "#ff9ba4", fontSize: "13px" }}>{authError}</p>}
            <button type="submit" disabled={authSubmitting} style={{ marginTop: "5px", padding: "13px", border: 0, borderRadius: "9px", background: "#efa94d", color: "#171717", fontWeight: 800, fontSize: "14px", cursor: authSubmitting ? "wait" : "pointer", opacity: authSubmitting ? .65 : 1 }}>{authSubmitting ? "Please wait..." : authMode === "login" ? "Sign in" : "Create account"}</button>
          </form>
          <p style={{ textAlign: "center", color: "#a5a9b6", fontSize: "13px", margin: "20px 0 0" }}>{authMode === "login" ? "New to Twiggy Genie?" : "Already have an account?"} <button type="button" onClick={() => { setAuthMode(authMode === "login" ? "register" : "login"); setAuthError(""); }} style={{ border: 0, background: "none", color: "#efa94d", font: "inherit", fontWeight: 700, cursor: "pointer" }}>{authMode === "login" ? "Create account" : "Sign in"}</button></p>
        </div>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <UtensilsCrossed size={23} />
          </div>
          <div>
            <h2>
              Twiggy<span>Genie</span>
            </h2>
            <p>YOUR AI FOOD COMPANION</p>
          </div>
        </div>

        <button
          className="new-chat"
          onClick={startNewConversation}
        >
          <Plus size={18} /> New conversation
        </button>

        <div className="sidebar-section">
          <span className="section-label">WORKSPACE</span>
          <button
            className={`side-link ${activePage === "assistant" ? "active" : ""}`}
            onClick={() => setActivePage("assistant")}
          >
            <MessageSquare size={18} /> AI Assistant
          </button>
          <button
            className={`side-link ${activePage === "history" ? "active" : ""}`}
            onClick={() => { setActivePage("history"); loadOrders(); }}
          >
            <History size={18} /> Order history
          </button>
          <button
            className={`side-link ${activePage === "orders" ? "active" : ""}`}
            onClick={() => { setActivePage("orders"); loadOrders(); }}
          >
            <ShoppingBag size={18} /> My orders
          </button>
        </div>

        <div className="sidebar-section">
          <span className="section-label">PREFERENCES</span>
          <button
            className={`side-link ${activePage === "settings" ? "active" : ""}`}
            onClick={() => {
              setActivePage("settings");
              loadProfile();
            }}
          >
            <Settings size={18} /> Settings
          </button>
        </div>

        <div className="sidebar-bottom">
          <button
            type="button"
            className="user-card"
            onClick={() => {
              setActivePage("settings");
              loadProfile();
            }}
            title="Open account settings"
            style={{
              width: "100%",
              textAlign: "left",
              color: "inherit",
              font: "inherit",
              cursor: "pointer",
            }}
          >
            <div className="avatar">{profileInitial}</div>
            <div className="user-info">
              <strong>{profileName}</strong>
              <span>{profileEmail || "Food explorer"}</span>
            </div>
            <Settings size={17} className="muted-icon" />
          </button>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div>
            <span className="breadcrumb">Workspace /</span>
            <strong>{activePage === "assistant" ? "AI Assistant" : activePage === "orders" ? "My Orders" : activePage === "history" ? "Order History" : "Settings"}</strong>
          </div>

          <div className="top-actions">
            <span className="location">
              <MapPin size={15} /> {selectedCity}
            </span>

            <button
              className="icon-button cart-toggle"
              onClick={() => setShowCart(!showCart)}
            >
              <ShoppingBag size={19} />
              <span className="cart-count">{totalItems}</span>
            </button>
          </div>
        </header>

        {activePage === "settings" ? (
          <section style={{ padding: "28px", overflowY: "auto", height: "calc(100vh - 85px)", color: "#fff", maxWidth: "900px" }}>
            <div style={{ marginBottom: "24px" }}>
              <h2 style={{ marginBottom: "6px" }}>Settings</h2>
              <p style={{ color: "#a5a9b6", margin: 0 }}>Manage your account, delivery details and food preferences.</p>
            </div>

            {profileLoading ? (
              <p>Loading your profile...</p>
            ) : !apiToken ? (
              <div style={{ background: "#191d27", border: "1px solid #343a49", borderRadius: "14px", padding: "20px" }}>
                <h3>Demo session cleared</h3>
                <p style={{ color: "#a5a9b6" }}>Refresh the page to start a new demo session. The demo currently uses automatic evaluation-token authentication.</p>
              </div>
            ) : (
              <div style={{ display: "grid", gap: "18px" }}>
                <section style={{ background: "#191d27", border: "1px solid #343a49", borderRadius: "14px", padding: "22px" }}>
                  <h3 style={{ marginTop: 0 }}>Account & delivery profile</h3>
                  {profileError && <p style={{ color: "#ff7777" }}>{profileError}</p>}
                  {profileMessage && <p style={{ color: "#64d69a" }}>{profileMessage}</p>}
                  {profile && (
                    <>
                      <p style={{ color: "#a5a9b6", fontSize: "13px", overflowWrap: "anywhere" }}>User ID: {profile.user_id || "—"}</p>
                      <form onSubmit={saveDeliveryAddress} style={{ display: "grid", gap: "10px", marginTop: "18px" }}>
                        <label htmlFor="delivery-address" style={{ fontWeight: 600 }}>Default delivery address</label>
                        <textarea id="delivery-address" value={addressDraft} onChange={(event) => setAddressDraft(event.target.value)} rows={3} maxLength={500} placeholder="Enter your delivery address" style={{ width: "100%", boxSizing: "border-box", resize: "vertical", padding: "12px", borderRadius: "9px", border: "1px solid #42495a", background: "#11151e", color: "#fff", font: "inherit" }} />
                        <button type="submit" disabled={savingAddress || !addressDraft.trim()} style={{ justifySelf: "start", background: "#efa94d", color: "#171717", border: 0, borderRadius: "8px", padding: "10px 16px", fontWeight: 700, cursor: "pointer", opacity: savingAddress || !addressDraft.trim() ? 0.6 : 1 }}>
                          {savingAddress ? "Saving..." : "Save delivery address"}
                        </button>
                      </form>
                    </>
                  )}
                </section>

                <section style={{ background: "#191d27", border: "1px solid #343a49", borderRadius: "14px", padding: "22px" }}>
                  <h3 style={{ marginTop: 0 }}>Food preferences</h3>
                  {profile ? (
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "14px" }}>
                      <div><span style={{ color: "#a5a9b6", fontSize: "12px" }}>Diet</span><p style={{ margin: "5px 0 0" }}>{profile.diet || "Not set"}</p></div>
                      <div><span style={{ color: "#a5a9b6", fontSize: "12px" }}>City</span><p style={{ margin: "5px 0 0" }}>{profile.city || "Not set"}</p></div>
                      <div><span style={{ color: "#a5a9b6", fontSize: "12px" }}>Default budget</span><p style={{ margin: "5px 0 0" }}>{profile.default_budget != null ? `₹${profile.default_budget}` : "Not set"}</p></div>
                      <div><span style={{ color: "#a5a9b6", fontSize: "12px" }}>Allergens</span><p style={{ margin: "5px 0 0" }}>{Array.isArray(profile.allergens) && profile.allergens.length ? profile.allergens.join(", ") : "None listed"}</p></div>
                    </div>
                  ) : <p style={{ color: "#a5a9b6" }}>Profile preferences will appear here once your profile loads.</p>}
                  <p style={{ color: "#a5a9b6", fontSize: "12px", marginBottom: 0 }}>Food preferences are currently read-only here; updates require a dedicated backend endpoint.</p>
                </section>

                <section style={{ background: "#191d27", border: "1px solid #343a49", borderRadius: "14px", padding: "22px" }}>
                  <h3 style={{ marginTop: 0 }}>Security & session</h3>
                  <p style={{ color: "#a5a9b6" }}>Authentication: {apiToken ? "Active · Bearer token" : "No active session"}</p>
                  <p style={{ color: "#a5a9b6", fontSize: "12px" }}>Your account is authenticated with a bearer token. Log out to end this browser session.</p>
                  <button onClick={clearDemoSession} style={{ background: "transparent", color: "#ff7777", border: "1px solid #ff7777", borderRadius: "8px", padding: "10px 16px", cursor: "pointer" }}>Log out</button>
                </section>
              </div>
            )}
          </section>
        ) : activePage === "assistant" ? (
        <div className="workspace">
          <section className="chat-section">
            <div className="chat-heading">
              <div className="genie-avatar">
                <Sparkles size={22} />
              </div>
              <div>
                <h3>Genie Assistant</h3>
                <span>
                  <i className="online-dot" /> Ready to help you
                </span>
              </div>
              <div className="model-label">GEMINI POWERED</div>
            </div>

            <div className="chat-messages">
              {messages.map((item, index) => (
                <div
                  key={index}
                  className={`message-row ${item.role}`}
                >
                  {item.role === "assistant" && (
                    <div className="message-avatar">
                      <Sparkles size={16} />
                    </div>
                  )}

                  <div className="message-content">
                    <span className="message-author">
                      {item.role === "assistant" ? "Genie" : "You"}
                    </span>
                    <div className="message-bubble">{item.text}</div>
                  </div>
                </div>
              ))}

              {isSending && (
                <div className="message-row assistant">
                  <div className="message-avatar">
                    <Sparkles size={16} />
                  </div>
                  <div className="message-content">
                    <span className="message-author">Genie</span>
                    <div className="message-bubble">Genie is thinking...</div>
                  </div>
                </div>
              )}

              <div className="discovery-heading">
                <div>
                  <h3>Explore restaurants</h3>
                  <p>Discover restaurants available in your city.</p>
                </div>

                <select
                  value={selectedCity}
                  onChange={(e) => setSelectedCity(e.target.value)}
                >
                  {CITIES.map((city) => (
                    <option key={city} value={city}>
                      {city}
                    </option>
                  ))}
                </select>
              </div>

              <div className="restaurant-grid">
                {loadingRestaurants ? (
                  <p>Loading restaurants...</p>
                ) : restaurantError ? (
                  <p>{restaurantError}</p>
                ) : filteredRestaurants.length === 0 ? (
                  <p>No restaurants found in {selectedCity}.</p>
                ) : (
                  filteredRestaurants.map((restaurant) => (
                    <article
                      className="restaurant-card"
                      key={restaurant.id}
                    >
                      <div className="restaurant-image">
                        <img
                          src={
                            CUISINE_IMAGES[restaurant.cuisine] ||
                            CUISINE_IMAGES.Healthy
                          }
                          alt={restaurant.cuisine}
                          loading="lazy"
                        />
                        <span className="restaurant-tag">
                          {restaurant.city}
                        </span>
                      </div>

                      <div className="restaurant-info">
                        <h4>{restaurant.name}</h4>
                        <p>{restaurant.cuisine}</p>

                        <div className="restaurant-meta">
                          <span>
                            <Star size={13} fill="currentColor" />
                            {restaurant.rating}
                          </span>
                          <span>
                            <MapPin size={13} />
                            {restaurant.city}
                          </span>
                        </div>

                        <div className="restaurant-footer">
                          <span>Explore menu</span>
                          <button
                            onClick={() => openMenu(restaurant)}
                            aria-label={`Open ${restaurant.name} menu`}
                          >
                            <Plus size={17} />
                          </button>
                        </div>
                      </div>
                    </article>
                  ))
                )}
              </div>
            </div>

            <div className="chat-composer">
              <div className="suggestions">
                {[
                  "Find vegetarian food",
                  "Show my cart",
                  "Track my order",
                ].map((suggestion) => (
                  <button
                    key={suggestion}
                    onClick={() => sendMessage(suggestion)}
                    disabled={authLoading || isSending}
                  >
                    {suggestion}
                  </button>
                ))}
              </div>

              <div className="input-box">
                <button className="attach-button" aria-label="Attach file">
                  <Paperclip size={19} />
                </button>

                <input
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  onKeyDown={(e) =>
                    e.key === "Enter" && !e.shiftKey && sendMessage()
                  }
                  placeholder="Ask Genie anything about food..."
                  disabled={authLoading || isSending}
                />

                <button
                  className="send-button"
                  onClick={() => sendMessage()}
                  disabled={authLoading || isSending || !message.trim()}
                  aria-label="Send message"
                >
                  <Send size={18} />
                </button>
              </div>

              <p className="disclaimer">
                Genie can make mistakes. Always review your order before
                confirming.
              </p>
            </div>
          </section>

          {showCart && (
            <aside className="cart-panel">
              <div className="cart-heading">
                <div>
                  <h3>
                    Your cart <span>{totalItems}</span>
                  </h3>
                  <p>Review your delicious picks</p>
                </div>

                <button
                  className="icon-button close-cart"
                  onClick={() => setShowCart(false)}
                >
                  <PanelRightClose size={19} />
                </button>
              </div>

              <div className="cart-restaurant">
                <div className="restaurant-mini-icon">
                  <ChefHat size={18} />
                </div>
                <div>
                  <strong>My active cart</strong>
                  <span>{selectedCity}</span>
                </div>
              </div>

              <div className="cart-items">
                {authLoading || cartLoading ? (
                  <p>Loading your cart...</p>
                ) : cartError ? (
                  <p style={{ color: "#ff7777", padding: "8px" }}>
                    {cartError}
                  </p>
                ) : cart.length === 0 ? (
                  <div className="empty-cart">
                    <ShoppingBag size={32} />
                    <strong>Your cart is empty</strong>
                    <span>Add something delicious!</span>
                  </div>
                ) : (
                  cart.map((item) => (
                    <div className="cart-item" key={item.dish_id}>
                      <div className="food-indicator" />

                      <div className="cart-item-info">
                        <strong>{item.name}</strong>
                        <span>₹{item.price}</span>
                      </div>

                      <div className="quantity-control">
                        <button
                          onClick={() => updateQuantity(item, -1)}
                          aria-label="Decrease quantity"
                        >
                          {item.quantity === 1 ? (
                            <Trash2 size={12} />
                          ) : (
                            <Minus size={12} />
                          )}
                        </button>

                        <span>{item.quantity}</span>

                        <button
                          onClick={() => updateQuantity(item, 1)}
                          aria-label="Increase quantity"
                        >
                          <Plus size={12} />
                        </button>
                      </div>
                    </div>
                  ))
                )}
              </div>

              <div className="cart-bottom">
                <div className="bill-row">
                  <span>Subtotal</span>
                  <strong>₹{subtotal.toFixed(2)}</strong>
                </div>

                <div className="bill-row">
                  <span>Delivery fee</span>
                  <strong>₹30</strong>
                </div>

                <div className="bill-total">
                  <span>Total</span>
                  <strong>
                    ₹{cart.length ? (subtotal + 30).toFixed(2) : "0.00"}
                  </strong>
                </div>

                <button
                  className="checkout-button"
                  onClick={() => sendMessage("Please preview my order")}
                  disabled={!cart.length || authLoading || isSending}
                >
                  Preview order <span>→</span>
                </button>

                <p className="secure-note">
                  🔒 Secure checkout · Approval required
                </p>
              </div>
            </aside>
          )}
        </div>
        ) : (
          <section style={{ padding: "28px", overflowY: "auto", height: "calc(100vh - 85px)", color: "#fff" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "24px" }}>
              <div>
                <h2 style={{ marginBottom: "6px" }}>{activePage === "orders" ? "My Orders" : "Order History"}</h2>
                <p style={{ color: "#a5a9b6", margin: 0 }}>
                  {activePage === "orders" ? "Track and manage your active orders." : "View your delivered and cancelled orders."}
                </p>
              </div>
              <button className="icon-button" onClick={() => loadOrders()} aria-label="Refresh orders">
                <History size={18} />
              </button>
            </div>

            {ordersLoading ? (
              <p>Loading your orders...</p>
            ) : ordersError ? (
              <p style={{ color: "#ff7777" }}>{ordersError}</p>
            ) : (() => {
              const activeStatuses = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY"];
              const visibleOrders = orders.filter(order =>
                activePage === "orders"
                  ? activeStatuses.includes(order.status)
                  : ["DELIVERED", "CANCELLED"].includes(order.status)
              );

              if (!visibleOrders.length) {
                return (
                  <div style={{ textAlign: "center", padding: "75px 20px", background: "#191d27", borderRadius: "14px" }}>
                    <ShoppingBag size={40} color="#efa94d" />
                    <h3>No {activePage === "orders" ? "active orders" : "order history"} yet</h3>
                    <p style={{ color: "#a5a9b6" }}>Your orders will appear here after you place them.</p>
                    <button className="new-chat" onClick={() => setActivePage("assistant")}>Explore restaurants</button>
                  </div>
                );
              }

              return (
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(300px, 1fr))", gap: "18px" }}>
                  {visibleOrders.map(order => {
                    const restaurant = restaurants.find(item => item.id === order.restaurant_id);
                    return (
                      <article key={order.id} style={{ background: "#191d27", border: "1px solid #343a49", borderRadius: "14px", padding: "20px" }}>
                        <div style={{ display: "flex", justifyContent: "space-between", gap: "10px" }}>
                          <strong>{restaurant?.name || `Restaurant ${order.restaurant_id}`}</strong>
                          <span style={{ color: order.status === "CANCELLED" ? "#ff7777" : order.status === "DELIVERED" ? "#64d69a" : "#efa94d", fontSize: "12px", fontWeight: 700 }}>
                            {order.status.replaceAll("_", " ")}
                          </span>
                        </div>
                        <p style={{ color: "#a5a9b6", fontSize: "11px", overflowWrap: "anywhere" }}>Order ID: {order.id}</p>
                        <div style={{ borderTop: "1px solid #343a49", borderBottom: "1px solid #343a49", padding: "12px 0", margin: "12px 0" }}>
                          {(order.items || []).map(item => (
                            <div key={item.id} style={{ display: "flex", justifyContent: "space-between", gap: "10px", marginBottom: "8px", fontSize: "13px" }}>
                              <span>{item.dish_name} × {item.quantity}</span>
                              <span>₹{(Number(item.unit_price) * item.quantity).toFixed(2)}</span>
                            </div>
                          ))}
                        </div>
                        <p style={{ fontSize: "12px", color: "#a5a9b6" }}>Delivery: {order.delivery_address}</p>
                        <p style={{ fontSize: "12px", color: "#a5a9b6" }}>{order.created_at ? new Date(order.created_at).toLocaleString() : ""}</p>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "14px" }}>
                          <strong style={{ color: "#efa94d" }}>₹{Number(order.total_amount).toFixed(2)}</strong>
                          <button onClick={() => setSelectedOrder(order)} style={{ padding: "8px 12px", borderRadius: "7px", border: "1px solid #efa94d", background: "transparent", color: "#efa94d", cursor: "pointer" }}>View details</button>
                        </div>
                        {activePage === "orders" && ["PLACED", "ACCEPTED"].includes(order.status) && (
                          <button onClick={() => cancelMyOrder(order.id)} style={{ width: "100%", marginTop: "12px", padding: "10px", borderRadius: "8px", border: "1px solid #ff7777", background: "transparent", color: "#ff7777", cursor: "pointer" }}>Cancel order</button>
                        )}
                      </article>
                    );
                  })}
                </div>
              );
            })()}
          </section>
        )}
      </main>

      {/* Order details modal */}
      {selectedOrder && (
        <div onClick={() => setSelectedOrder(null)} style={{ position: "fixed", inset: 0, zIndex: 1100, background: "rgba(0,0,0,0.75)", display: "flex", justifyContent: "center", alignItems: "center", padding: "20px" }}>
          <div onClick={e => e.stopPropagation()} style={{ background: "#1c202b", color: "#fff", width: "min(500px, 100%)", padding: "24px", borderRadius: "14px", border: "1px solid #343a49" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <h2>Order Details</h2>
              <button className="icon-button" onClick={() => setSelectedOrder(null)}><X size={19} /></button>
            </div>
            <p style={{ overflowWrap: "anywhere", color: "#a5a9b6", fontSize: "12px" }}>Order ID: {selectedOrder.id}</p>
            <p>Status: {selectedOrder.status.replaceAll("_", " ")}</p>
            <p>Delivery address: {selectedOrder.delivery_address}</p>
            <hr style={{ borderColor: "#343a49" }} />
            {(selectedOrder.items || []).map(item => (
              <p key={item.id}>{item.dish_name} × {item.quantity} — ₹{(Number(item.unit_price) * item.quantity).toFixed(2)}</p>
            ))}
            <hr style={{ borderColor: "#343a49" }} />
            <h3 style={{ color: "#efa94d" }}>Total: ₹{Number(selectedOrder.total_amount).toFixed(2)}</h3>
          </div>
        </div>
      )}

      {/* Restaurant menu modal */}
      {selectedRestaurant && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            zIndex: 1000,
            background: "rgba(0,0,0,0.75)",
            display: "flex",
            justifyContent: "center",
            alignItems: "center",
            padding: "20px",
          }}
          onClick={() => setSelectedRestaurant(null)}
        >
          <div
            style={{
              background: "#1c202b",
              color: "#fff",
              width: "min(850px, 100%)",
              maxHeight: "85vh",
              overflowY: "auto",
              borderRadius: "16px",
              padding: "24px",
              border: "1px solid #343a49",
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: "12px",
              }}
            >
              <div>
                <h2 style={{ margin: 0 }}>
                  {selectedRestaurant.name}
                </h2>
                <p style={{ color: "#a5a9b6", marginTop: "6px" }}>
                  {selectedRestaurant.cuisine} · {selectedRestaurant.city}
                </p>
              </div>

              <button
                className="icon-button"
                onClick={() => setSelectedRestaurant(null)}
              >
                <X size={20} />
              </button>
            </div>

            <hr style={{ borderColor: "#343a49", margin: "20px 0" }} />

            {loadingMenu ? (
              <p>Loading menu...</p>
            ) : menuError ? (
              <p>{menuError}</p>
            ) : menu.length === 0 ? (
              <p>No dishes found for this restaurant.</p>
            ) : (
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns:
                    "repeat(auto-fill, minmax(220px, 1fr))",
                  gap: "14px",
                }}
              >
                {menu.map((dish) => (
                  <div
                    key={dish.id}
                    style={{
                      background: "#252b38",
                      padding: "16px",
                      borderRadius: "12px",
                      border: "1px solid #353c4c",
                    }}
                  >
                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        gap: "8px",
                      }}
                    >
                      <strong>{dish.name}</strong>
                      <span
                        style={{
                          color: "#f2ad52",
                          whiteSpace: "nowrap",
                        }}
                      >
                        ₹{Number(dish.price).toFixed(0)}
                      </span>
                    </div>

                    <div
                      style={{
                        color: "#a5a9b6",
                        fontSize: "12px",
                        marginTop: "10px",
                        display: "flex",
                        gap: "8px",
                        flexWrap: "wrap",
                      }}
                    >
                      <span>
                        {dish.veg_type === "veg" ? "🟢 Veg" : "🔴 Non-veg"}
                      </span>
                      <span>⭐ {dish.rating}</span>
                      <span>
                        <Clock
                          size={12}
                          style={{ verticalAlign: "middle" }}
                        />{" "}
                        {dish.prep_minutes} min
                      </span>
                    </div>

                    <p style={{ color: "#a5a9b6", fontSize: "12px" }}>
                      {dish.jain_friendly
                        ? "Jain friendly"
                        : "Not marked Jain friendly"}
                    </p>

                    {dish.allergens?.length > 0 && (
                      <p style={{ color: "#e6a34a", fontSize: "12px" }}>
                        Allergens: {dish.allergens.join(", ")}
                      </p>
                    )}

                    <button
                      onClick={() => addDishToCart(dish)}
                      disabled={!apiToken}
                      style={{
                        background: "#efa94d",
                        color: "#171717",
                        border: 0,
                        borderRadius: "8px",
                        padding: "9px 14px",
                        fontWeight: 700,
                        width: "100%",
                        cursor: "pointer",
                        opacity: apiToken ? 1 : 0.5,
                      }}
                    >
                      <Plus
                        size={14}
                        style={{ verticalAlign: "middle" }}
                      />{" "}
                      Add to cart
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
