# Mini BI Engine Dashboard

A comprehensive Business Intelligence dashboard built with Streamlit for analyzing sales data, revenue patterns, and optimization strategies.

## Features

### 📊 Data Analysis
- **Data Profiling**: Comprehensive dataset overview with statistics and data quality metrics
- **Revenue Analysis**: Total revenue, averages, and distribution analysis
- **Top Entities**: Identify highest-performing stores/locations
- **Pareto Analysis**: 80/20 rule analysis for revenue concentration
- **Seasonality Analysis**: Monthly revenue patterns and seasonality indices
- **Volatility Analysis**: Revenue stability and risk assessment across entities

### 🎯 Business Intelligence
- **Revenue Concentration**: Analyze how revenue is distributed across top performers
- **Resource Optimization**: Optimize budget allocation using revenue and risk metrics
- **Interactive Visualizations**: Charts and graphs for all analyses

### 📱 User Interface
- **File Upload**: Support for custom CSV datasets
- **Interactive Dashboard**: Navigate through different analysis modules
- **Real-time Metrics**: Formatted currency display in millions/billions
- **Export Capabilities**: Generate Excel reports and download processed data

## Installation

1. **Clone or download the project files**

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application:**
   ```bash
   streamlit run app.py
   ```

4. **Open your browser** to the URL shown (typically )

## Usage

### Data Upload
- Use the sidebar to upload your own CSV file, or the app will automatically load the default Walmart sales dataset
- The app automatically detects date columns and creates Year/Month columns for time-based analysis

### Navigation
Use the sidebar navigation to explore different analysis modules:

1. **Overview**: Key metrics and revenue trends
2. **Data Profiling**: Dataset structure and statistics
3. **Revenue Analysis**: Detailed revenue breakdowns
4. **Top Entities**: Best performing stores/locations
5. **Pareto Analysis**: 80/20 rule visualization
6. **Seasonality**: Monthly patterns and seasonality
7. **Volatility Analysis**: Revenue stability metrics
8. **Revenue Concentration**: Market concentration analysis
9. **Optimization**: Budget allocation optimization
10. **Reports**: Export and download options

## Data Format

The application expects CSV files with:
- At least one numeric column (automatically detected as revenue column)
- Optional: Date column (for time-based analysis)
- Optional: Store/Entity column (for entity-based analysis)

### Sample Data Structure
```
Store,Date,Weekly_Sales,Holiday_Flag,Temperature,Fuel_Price,CPI,Unemployment
1,05-02-2010,1643690.90,0,42.31,2.572,211.096358,8.106
1,12-02-2010,1641957.44,1,38.51,2.548,211.242170,8.106
...
```

## Key Features

### Currency Formatting
- Amounts ≥ $1B display as "$X.XXB"
- Amounts ≥ $1M display as "$X.XXM"
- Smaller amounts display with commas

### Interactive Elements
- Sliders for parameter adjustment
- Buttons for triggering analyses
- Download buttons for data export
- Responsive charts and visualizations

## Backend Architecture

The application consists of several Python modules:

- `app.py`: Main Streamlit application
- `data_loader.py`: Data loading and preprocessing
- `analyzer.py`: Core analysis functions
- `optimizer.py`: Resource optimization algorithms
- `profiler.py`: Data profiling utilities
- `report_generator.py`: Report generation

## Requirements

- Python 3.8+
- Streamlit
- Pandas
- Matplotlib
- OpenPyXL
- PuLP (for optimization)
- NumPy

## Troubleshooting

### Common Issues

1. **"No module named 'streamlit'"**: Install requirements with `pip install -r requirements.txt`

2. **"File not found"**: Ensure CSV file is in the correct path or upload via the interface

3. **"No numeric columns"**: Check that your CSV contains numeric data columns

4. **Port already in use**: Streamlit will suggest an alternative port

### Performance Tips

- For large datasets, consider sampling or filtering data
- Close unused browser tabs to free memory
- Use the sidebar controls to limit data display

## Contributing

To extend the application:

1. Add new analysis functions in `analyzer.py`
2. Create corresponding UI sections in `app.py`
3. Update the navigation in the sidebar
4. Add appropriate visualizations

## License

This project is open source and available under the MIT License.