package demo;

import java.util.List;

public abstract class Base implements Shape {
    protected String name;
    private int id;
    public static final int MAX = 10;

    protected Base(String name) {
        this.name = name;
    }

    public abstract double area();

    public String getName() {
        return name;
    }

    private void secret() {
    }
}
