import pandas as pd

# Original DataFrame
df = pd.DataFrame({"id": [1, 2]})
print("Original df:\n", df, "\n")

# --- Case 1: Mutating the argument (no copy) ---
def mutate(df_arg):
    # This directly modifies the object referenced by both df and df_arg
    df_arg["new_col"] = [10, 20]   # in-place change

mutate(df)
print("After mutate(df):\n", df, "\n")   # df now has new_col!

# --- Case 2: Rebinding the argument ---
def rebind(df_arg):
    # Here we reassign df_arg to a new DataFrame
    # This does NOT affect the caller's df, since rebind only changes its *local reference*
    df_arg = pd.DataFrame({"x":[9, 9]})
    print("Inside rebind, df_arg is now:\n", df_arg)

rebind(df)
print("After rebind(df):\n", df, "\n")   # df is unchanged (still has new_col)

# --- Case 3: Using .copy() inside a function ---
def safe_copy(df_arg):
    # Make an independent copy so we don’t touch the caller’s df
    df_copy = df_arg.copy()
    df_copy["copied_col"] = [100, 200]   # modify the copy
    return df_copy

df_new = safe_copy(df)
print("After safe_copy(df), returned DataFrame:\n", df_new, "\n")
print("Caller df after safe_copy:\n", df, "\n")   # original df unaffected