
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

const API_URL = "http://127.0.0.1:8000";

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
  const [selectedOrderLoading, setSelectedOrderLoading] = useState(false);
  const [selectedOrderError, setSelectedOrderError] = useState("");

  // Account settings and profile
  const [profile, setProfile] = useState(null);
  const [profileLoading, setProfileLoading] = useState(false);
  const [profileError, setProfileError] = useState("");
  const [profileMessage, setProfileMessage] = useState("");
  const [addressDraft, setAddressDraft] = useState("");
  const [savingAddress, setSavingAddress] = useState(false);
  const [preferencesDraft, setPreferencesDraft] = useState({
    city: "Bengaluru",
    diet: "veg",
    allergens: "",
    default_budget: "1000",
  });
  const [savingPreferences, setSavingPreferences] = useState(false);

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

  // Create or restore test authentication
  useEffect(() => {
    let cancelled = false;

    async function initializeAuth() {
      try {
        let token = sessionStorage.getItem("twiggy_token");

        if (!token) {
          const response = await fetch(`${API_URL}/api/eval/token`, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
            },
            body: JSON.stringify({
              diet: "veg",
              allergens: [],
              city: "Bengaluru",
              budget: 1000,
            }),
          });

          if (!response.ok) {
            throw new Error("Authentication failed");
          }

          const data = await response.json();
          token = data.token;

          sessionStorage.setItem("twiggy_token", token);
        }

        if (!cancelled) {
          setApiToken(token);
        }
      } catch (error) {
        console.error("Authentication error:", error);
        if (!cancelled) {
          setCartError("Authentication failed. Please refresh the page.");
        }
      } finally {
        if (!cancelled) {
          setAuthLoading(false);
        }
      }
    }

    initializeAuth();

    return () => {
      cancelled = true;
    };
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
      setPreferencesDraft({
        city: data.city || "Bengaluru",
        diet: data.diet || "veg",
        allergens: Array.isArray(data.allergens) ? data.allergens.join(", ") : "",
        default_budget: String(data.default_budget ?? "1000"),
      });
      setSelectedCity(data.city || "Bengaluru");
    } catch (error) {
      console.error("Profile error:", error);
      setProfileError(error.message);
    } finally {
      setProfileLoading(false);
    }
  }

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

  async function savePreferences(event) {
    event.preventDefault();

    const budget = Number(preferencesDraft.default_budget);
    const allergens = preferencesDraft.allergens
      .split(",")
      .map((item) => item.trim().toLowerCase())
      .filter(Boolean);

    if (!Number.isFinite(budget) || budget <= 0) {
      setProfileError("Please enter a valid budget greater than zero.");
      return;
    }

    try {
      setSavingPreferences(true);
      setProfileError("");
      setProfileMessage("");

      const response = await fetch(`${API_URL}/api/auth/me/preferences`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${apiToken}`,
        },
        body: JSON.stringify({
          city: preferencesDraft.city,
          diet: preferencesDraft.diet,
          allergens,
          default_budget: budget,
        }),
      });

      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        const detail = Array.isArray(data.detail)
          ? data.detail.map((item) => item.msg).join(", ")
          : data.detail;
        throw new Error(detail || "Unable to update food preferences.");
      }

      setProfile(data);
      setSelectedCity(data.city || preferencesDraft.city);
      setPreferencesDraft({
        city: data.city || preferencesDraft.city,
        diet: data.diet || preferencesDraft.diet,
        allergens: Array.isArray(data.allergens) ? data.allergens.join(", ") : "",
        default_budget: String(data.default_budget ?? budget),
      });
      setProfileMessage("Food preferences updated successfully.");
    } catch (error) {
      setProfileError(error.message);
    } finally {
      setSavingPreferences(false);
    }
  }

  function clearDemoSession() {
    const confirmed = window.confirm(
      "Clear this demo session from this browser tab? Refreshing the demo will automatically create a new evaluation user."
    );
    if (!confirmed) return;

    sessionStorage.removeItem("twiggy_token");
    sessionStorage.removeItem("twiggy_conversation_id");
    setApiToken("");
    setCart([]);
    setOrders([]);
    setProfile(null);
    setProfileMessage("");
    setActivePage("settings");
  }

  async function refreshSelectedOrder(orderId = selectedOrder?.id) {
    if (!orderId || !apiToken) return;

    try {
      setSelectedOrderLoading(true);
      setSelectedOrderError("");
      const response = await fetch(`${API_URL}/orders/${orderId}`, {
        headers: { Authorization: `Bearer ${apiToken}` },
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "Unable to refresh order tracking.");
      }
      setSelectedOrder(data);
      await loadOrders();
    } catch (error) {
      setSelectedOrderError(error.message);
    } finally {
      setSelectedOrderLoading(false);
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
          <div className="user-card">
            <div className="avatar">D</div>
            <div className="user-info">
              <strong>Deepanshu</strong>
              <span>Food explorer</span>
            </div>
            <Settings size={17} className="muted-icon" />
          </div>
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
                    <form onSubmit={savePreferences} style={{ display: "grid", gap: "14px" }}>
                      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "14px" }}>
                        <label style={{ display: "grid", gap: "7px", fontSize: "13px" }}>
                          City
                          <select
                            value={preferencesDraft.city}
                            onChange={(event) => setPreferencesDraft((previous) => ({ ...previous, city: event.target.value }))}
                            style={{ padding: "11px", borderRadius: "8px", border: "1px solid #42495a", background: "#11151e", color: "#fff", font: "inherit" }}
                          >
                            {CITIES.map((city) => <option key={city} value={city}>{city}</option>)}
                          </select>
                        </label>
                        <label style={{ display: "grid", gap: "7px", fontSize: "13px" }}>
                          Dietary preference
                          <select
                            value={preferencesDraft.diet}
                            onChange={(event) => setPreferencesDraft((previous) => ({ ...previous, diet: event.target.value }))}
                            style={{ padding: "11px", borderRadius: "8px", border: "1px solid #42495a", background: "#11151e", color: "#fff", font: "inherit" }}
                          >
                            <option value="veg">Vegetarian</option>
                            <option value="jain">Jain</option>
                            <option value="eggetarian">Eggetarian</option>
                            <option value="nonveg">Non-vegetarian</option>
                          </select>
                        </label>
                        <label style={{ display: "grid", gap: "7px", fontSize: "13px" }}>
                          Default budget (₹)
                          <input
                            type="number"
                            min="1"
                            max="100000"
                            step="1"
                            value={preferencesDraft.default_budget}
                            onChange={(event) => setPreferencesDraft((previous) => ({ ...previous, default_budget: event.target.value }))}
                            style={{ padding: "11px", borderRadius: "8px", border: "1px solid #42495a", background: "#11151e", color: "#fff", font: "inherit" }}
                          />
                        </label>
                      </div>

                      <label style={{ display: "grid", gap: "7px", fontSize: "13px" }}>
                        Allergens
                        <input
                          type="text"
                          value={preferencesDraft.allergens}
                          onChange={(event) => setPreferencesDraft((previous) => ({ ...previous, allergens: event.target.value }))}
                          placeholder="Example: peanut, dairy, soy"
                          style={{ padding: "11px", borderRadius: "8px", border: "1px solid #42495a", background: "#11151e", color: "#fff", font: "inherit" }}
                        />
                        <span style={{ color: "#a5a9b6", fontSize: "11px" }}>Separate allergens with commas. Leave blank if you have none.</span>
                      </label>

                      <div style={{ display: "flex", flexWrap: "wrap", gap: "8px", color: "#a5a9b6", fontSize: "12px" }}>
                        <span>Current profile:</span>
                        <span>{profile.diet}</span>
                        <span>·</span>
                        <span>{profile.city}</span>
                        <span>·</span>
                        <span>₹{profile.default_budget}</span>
                      </div>

                      <button
                        type="submit"
                        disabled={savingPreferences}
                        style={{ justifySelf: "start", background: "#efa94d", color: "#171717", border: 0, borderRadius: "8px", padding: "10px 16px", fontWeight: 700, cursor: "pointer", opacity: savingPreferences ? 0.6 : 1 }}
                      >
                        {savingPreferences ? "Saving..." : "Save food preferences"}
                      </button>
                    </form>
                  ) : (
                    <p style={{ color: "#a5a9b6" }}>Profile preferences will appear here once your profile loads.</p>
                  )}
                </section>

                <section style={{ background: "#191d27", border: "1px solid #343a49", borderRadius: "14px", padding: "22px" }}>
                  <h3 style={{ marginTop: 0 }}>Security & session</h3>
                  <p style={{ color: "#a5a9b6" }}>Authentication: {apiToken ? "Active · Bearer token" : "No active session"}</p>
                  <p style={{ color: "#a5a9b6", fontSize: "12px" }}>This contest demo automatically creates an evaluation user when the page is refreshed without a token. Clearing the session removes the current browser-tab token.</p>
                  <button onClick={clearDemoSession} style={{ background: "transparent", color: "#ff7777", border: "1px solid #ff7777", borderRadius: "8px", padding: "10px 16px", cursor: "pointer" }}>Clear demo session</button>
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
                          <button onClick={() => { setSelectedOrder(order); setSelectedOrderError(""); }} style={{ padding: "8px 12px", borderRadius: "7px", border: "1px solid #efa94d", background: "transparent", color: "#efa94d", cursor: "pointer" }}>Track order</button>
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
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "12px" }}>
              <div>
                <h2 style={{ marginBottom: "4px" }}>Order Tracking</h2>
                <span style={{ color: "#a5a9b6", fontSize: "12px" }}>Live order status from Twiggy Genie</span>
              </div>
              <button className="icon-button" onClick={() => setSelectedOrder(null)} aria-label="Close order tracking"><X size={19} /></button>
            </div>
            <p style={{ overflowWrap: "anywhere", color: "#a5a9b6", fontSize: "12px" }}>Order ID: {selectedOrder.id}</p>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "10px", background: "#252b38", borderRadius: "10px", padding: "12px" }}>
              <strong>Status: {selectedOrder.status.replaceAll("_", " ")}</strong>
              <button onClick={() => refreshSelectedOrder(selectedOrder.id)} disabled={selectedOrderLoading} style={{ border: "1px solid #efa94d", borderRadius: "7px", background: "transparent", color: "#efa94d", padding: "7px 10px", cursor: "pointer", opacity: selectedOrderLoading ? 0.6 : 1 }}>{selectedOrderLoading ? "Refreshing..." : "Refresh status"}</button>
            </div>
            {selectedOrderError && <p style={{ color: "#ff7777", fontSize: "13px" }}>{selectedOrderError}</p>}
            {(() => {
              const steps = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"];
              const currentIndex = steps.indexOf(selectedOrder.status);
              const cancelled = selectedOrder.status === "CANCELLED";
              return (
                <div style={{ margin: "18px 0", padding: "14px", background: "#191d27", borderRadius: "10px" }}>
                  <strong style={{ display: "block", marginBottom: "14px" }}>Order progress</strong>
                  {cancelled ? (
                    <p style={{ color: "#ff7777", margin: 0 }}>This order has been cancelled.</p>
                  ) : (
                    <div style={{ display: "grid", gap: "11px" }}>
                      {steps.map((step, index) => {
                        const complete = currentIndex >= index;
                        return (
                          <div key={step} style={{ display: "flex", alignItems: "center", gap: "10px", color: complete ? "#64d69a" : "#777f90", fontSize: "13px" }}>
                            <span style={{ width: "19px", height: "19px", borderRadius: "50%", display: "grid", placeItems: "center", background: complete ? "#245b43" : "#303645", color: complete ? "#9af0c0" : "#9aa1b0", fontSize: "11px", flexShrink: 0 }}>{complete ? "✓" : index + 1}</span>
                            <span>{step.replaceAll("_", " ")}</span>
                            {index === currentIndex && <span style={{ marginLeft: "auto", color: "#efa94d", fontSize: "11px" }}>CURRENT</span>}
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              );
            })()}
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

