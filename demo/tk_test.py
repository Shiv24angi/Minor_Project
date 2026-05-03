import tkinter as tk

root = tk.Tk()
root.attributes("-fullscreen", True)
root.attributes("-topmost", True)
root.attributes("-alpha", 0.06)   # much subtler
root.overrideredirect(True)
root.configure(bg="#FFE4B5")      # soft warm tone

print("Subtle night light ON for 5 seconds...")
root.after(10000, root.destroy)
root.mainloop()

print("Overlay closed.")
