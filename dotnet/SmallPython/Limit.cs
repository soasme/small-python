namespace SmallPython;

/// <summary>The bounds <see cref="Interpreter.SetLimit"/> sets, numbered as spy.h's SPY_LIMIT_ constants.</summary>
public enum Limit
{
    /// <summary>Steps of each top-level operation; 0 is unlimited.</summary>
    Steps,
    /// <summary>Bytes the engine holds; 0 is unlimited.</summary>
    Memory,
    /// <summary>Bytes each top-level operation prints; 0 is unlimited.</summary>
    Output,
    /// <summary>Python call depth.</summary>
    Recursion,
    /// <summary>Digits of int-str conversions; 0 is unlimited, otherwise at least 640.</summary>
    IntDigits,
    /// <summary>Bytes of C stack the engine may use.</summary>
    Stack,
}
