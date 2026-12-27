package ann;

public @interface Marker {
    String value() default "";

    class Util {
        static String describe(Marker m) {
            return m.value();
        }
    }
}
