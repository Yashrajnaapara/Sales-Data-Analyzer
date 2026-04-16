def profile_data(df):
    print("Preveu:\n",df.head(5))
    print("Shape:",df.shape)
    print("\nColumns:")
    print(df.columns)
    print("\nMissing values:")
    print(df.isnull().sum())
    print("\nSummary statistics:")
    print(df.describe())